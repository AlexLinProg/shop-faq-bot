import sqlite3

from shopbot.db import SELECTION_TTL, Storage


def test_seed_topics(db):
    assert [t["key"] for t in db.topics()] == ["delivery", "payment", "return", "hours"]


def test_seed_keeps_owner_texts(tmp_path):
    path = str(tmp_path / "shop.db")
    Storage(path).update_topic("delivery", answer="свой текст", keywords="курьер")
    db = Storage(path)  # перезапуск
    assert db.topic("delivery")["answer"] == "свой текст"
    assert db.topic("delivery")["keywords"] == "курьер"


def test_migrate_old_db(tmp_path):
    path = str(tmp_path / "old.db")
    conn = sqlite3.connect(path)
    conn.execute("CREATE TABLE topics (key TEXT PRIMARY KEY, title TEXT NOT NULL, answer TEXT NOT NULL, "
                 "position INTEGER NOT NULL DEFAULT 0)")
    conn.execute("INSERT INTO topics VALUES ('delivery', 'Доставка', 'старый ответ', 0)")
    conn.commit()
    conn.close()
    db = Storage(path)
    t = db.topic("delivery")
    assert t["answer"] == "старый ответ"
    assert "достав" in t["keywords"]
    assert len(db.topics()) == 4


def test_update_topic_ignores_unknown_fields(db):
    db.update_topic("payment", answer="картой", position=99, hidden=1)
    t = db.topic("payment")
    assert t["answer"] == "картой"
    assert t["position"] == 1
    assert t["hidden"] == 0


def test_own_topic_and_hide(db):
    key = db.add_topic("Самовывоз")
    assert db.topic_by_title("Самовывоз")["key"] == key
    assert db.title_taken("Самовывоз")
    db.set_topic_hidden(key, True)
    assert db.topic_by_title("Самовывоз") is None
    assert key not in [t["key"] for t in db.topics()]
    assert key in [t["key"] for t in db.topics(with_hidden=True)]
    assert db.add_topic("Опт") != key


def test_replace_catalog_hides_missing(db):
    old = {p["sku"]: p["id"] for p in db.products()}
    db.replace_catalog([{"sku": "tea-01", "title": "Пуэр", "price": 1000, "description": ""}])
    products = db.products()
    assert [p["sku"] for p in products] == ["tea-01"]
    assert products[0]["id"] == old["tea-01"]  # id не поменялся, старые вопросы не теряются
    assert db.product(old["ware-01"])["active"] == 0


def test_selection_expires(db):
    db.select_product(7, 1, now=1000)
    assert db.selected_product(7, now=1000 + 60)["id"] == 1
    assert db.selected_product(7, now=1000 + SELECTION_TTL + 1) is None
    db.select_product(7, 2, now=1000)
    db.clear_selection(7)
    assert db.selected_product(7, now=1000) is None


def test_question_lifecycle(db):
    qid = db.add_question(7, "Аня", "есть пуэр?", product_id=1, now=100)
    assert db.question(qid)["status"] == "new"
    db.set_forwarded(qid, -100, 55)
    assert db.question_by_manager_message(-100, 55)["id"] == qid
    assert db.count_open() == 1
    db.link_manager_message(-100, 56, qid)  # подсказка «ответ на #N»
    assert db.question_by_manager_message(-100, 56)["id"] == qid
    db.set_answered(qid, "есть", now=200)
    q = db.question(qid)
    assert (q["status"], q["answer"], q["answered_at"]) == ("answered", "есть", 200)
    assert db.count_open() == 0


def test_stats_and_limit(db):
    a = db.add_question(7, "Аня", "доставка?", now=100)
    db.set_auto_answered(a, "delivery")
    b = db.add_question(7, "Аня", "вопрос", now=100)
    db.set_forwarded(b, -100, 1)
    c = db.add_question(8, "Олег", "вопрос", now=100)
    db.set_forwarded(c, -100, 2)
    db.set_answered(c, "ок")
    db.add_question(7, "Аня", "старый", now=10)
    assert db.stats(since=50) == {"total": 3, "auto": 1, "manager": 2, "answered": 1}
    assert db.sent_to_manager_since(7, 50) == 1
    assert db.sent_to_manager_since(7, 101) == 0
