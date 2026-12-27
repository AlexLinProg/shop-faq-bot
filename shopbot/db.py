import sqlite3
import time

from shopbot.seed import TOPICS

SCHEMA = """
CREATE TABLE IF NOT EXISTS topics (
    key TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    answer TEXT NOT NULL,
    keywords TEXT NOT NULL DEFAULT '',
    position INTEGER NOT NULL DEFAULT 0,
    hidden INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY,
    sku TEXT NOT NULL UNIQUE,
    title TEXT NOT NULL,
    price INTEGER NOT NULL DEFAULT 0,
    description TEXT NOT NULL DEFAULT '',
    active INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY,
    product_id INTEGER,
    selected_at INTEGER
);

CREATE TABLE IF NOT EXISTS questions (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL,
    user_name TEXT NOT NULL DEFAULT '',
    product_id INTEGER,
    text TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'new',
    topic_key TEXT,
    manager_chat_id INTEGER,
    manager_msg_id INTEGER,
    answer TEXT,
    created_at INTEGER NOT NULL,
    answered_at INTEGER
);

-- какие сообщения в чате менеджера относятся к какому вопросу (сам вопрос и подсказки «ответ на #N»)
CREATE TABLE IF NOT EXISTS manager_links (
    chat_id INTEGER NOT NULL,
    message_id INTEGER NOT NULL,
    question_id INTEGER NOT NULL,
    PRIMARY KEY (chat_id, message_id)
);
"""

# сколько секунд держим выбранный товар как контекст вопроса
SELECTION_TTL = 2 * 60 * 60


class Storage:
    def __init__(self, path):
        self.conn = sqlite3.connect(path)
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA)
        self._migrate()
        self._seed()

    def _migrate(self):
        # база могла остаться от старой версии без новых колонок
        cols = [r["name"] for r in self.conn.execute("PRAGMA table_info(topics)")]
        if "hidden" not in cols:
            self.conn.execute("ALTER TABLE topics ADD COLUMN hidden INTEGER NOT NULL DEFAULT 0")
            self.conn.commit()
        if "keywords" not in cols:
            self.conn.execute("ALTER TABLE topics ADD COLUMN keywords TEXT NOT NULL DEFAULT ''")
            for t in TOPICS:
                self.conn.execute(
                    "UPDATE topics SET keywords = ? WHERE key = ?", (t["keywords"], t["key"])
                )
            self.conn.commit()

    def _seed(self):
        # добавляем только недостающие темы, тексты владельца не трогаем
        for pos, t in enumerate(TOPICS):
            self.conn.execute(
                "INSERT OR IGNORE INTO topics (key, title, answer, keywords, position) VALUES (?, ?, ?, ?, ?)",
                (t["key"], t["title"], t["answer"], t["keywords"], pos),
            )
        self.conn.commit()

    def topics(self, with_hidden=False):
        where = "" if with_hidden else "WHERE hidden = 0"
        return self.conn.execute(f"SELECT * FROM topics {where} ORDER BY position").fetchall()

    def topic(self, key):
        return self.conn.execute("SELECT * FROM topics WHERE key = ?", (key,)).fetchone()

    def update_topic(self, key, **fields):
        allowed = {"title", "answer", "keywords"}
        fields = {k: v for k, v in fields.items() if k in allowed}
        if not fields:
            return
        sets = ", ".join(f"{k} = ?" for k in fields)
        with self.conn:
            self.conn.execute(f"UPDATE topics SET {sets} WHERE key = ?", (*fields.values(), key))

    def add_topic(self, title):
        with self.conn:
            pos, n = self.conn.execute("SELECT COALESCE(MAX(position), 0) + 1, COUNT(*) FROM topics").fetchone()
            key = f"own{n + 1}"
            while self.topic(key):
                n += 1
                key = f"own{n + 1}"
            self.conn.execute(
                "INSERT INTO topics (key, title, answer, keywords, position) VALUES (?, ?, ?, '', ?)",
                (key, title, "Ответ пока не заполнен.", pos),
            )
        return key

    def set_topic_hidden(self, key, hidden):
        # тему не удаляем, а прячем: встроенные иначе вернутся при запуске, да и вопросы на неё ссылаются
        with self.conn:
            self.conn.execute("UPDATE topics SET hidden = ? WHERE key = ?", (int(hidden), key))

    def topic_by_title(self, title):
        return self.conn.execute(
            "SELECT * FROM topics WHERE title = ? AND hidden = 0", (title,)
        ).fetchone()

    def title_taken(self, title):
        return self.conn.execute("SELECT 1 FROM topics WHERE title = ?", (title,)).fetchone() is not None

    def products(self):
        return self.conn.execute("SELECT * FROM products WHERE active = 1 ORDER BY id").fetchall()

    def product(self, product_id):
        return self.conn.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()

    def has_products(self):
        return self.conn.execute("SELECT 1 FROM products LIMIT 1").fetchone() is not None

    def replace_catalog(self, items):
        # товары по sku не удаляем, а прячем: на них могут ссылаться старые вопросы
        with self.conn:
            self.conn.execute("UPDATE products SET active = 0")
            for it in items:
                self.conn.execute(
                    "INSERT INTO products (sku, title, price, description, active) VALUES (?, ?, ?, ?, 1) "
                    "ON CONFLICT(sku) DO UPDATE SET title = excluded.title, price = excluded.price, "
                    "description = excluded.description, active = 1",
                    (it["sku"], it["title"], it["price"], it["description"]),
                )
        return len(items)

    def select_product(self, user_id, product_id, now=None):
        with self.conn:
            self.conn.execute(
                "INSERT INTO users (user_id, product_id, selected_at) VALUES (?, ?, ?) "
                "ON CONFLICT(user_id) DO UPDATE SET product_id = excluded.product_id, "
                "selected_at = excluded.selected_at",
                (user_id, product_id, int(now or time.time())),
            )

    def clear_selection(self, user_id):
        with self.conn:
            self.conn.execute("UPDATE users SET product_id = NULL WHERE user_id = ?", (user_id,))

    def selected_product(self, user_id, now=None):
        row = self.conn.execute(
            "SELECT p.*, u.selected_at FROM users u JOIN products p ON p.id = u.product_id "
            "WHERE u.user_id = ?",
            (user_id,),
        ).fetchone()
        if not row or (now or time.time()) - row["selected_at"] > SELECTION_TTL:
            return None
        return row

    def add_question(self, user_id, user_name, text, product_id=None, now=None):
        with self.conn:
            cur = self.conn.execute(
                "INSERT INTO questions (user_id, user_name, product_id, text, created_at) "
                "VALUES (?, ?, ?, ?, ?)",
                (user_id, user_name, product_id, text, int(now or time.time())),
            )
        return cur.lastrowid

    def question(self, question_id):
        return self.conn.execute("SELECT * FROM questions WHERE id = ?", (question_id,)).fetchone()

    def set_auto_answered(self, question_id, topic_key):
        with self.conn:
            self.conn.execute(
                "UPDATE questions SET status = 'auto', topic_key = ? WHERE id = ?",
                (topic_key, question_id),
            )

    def set_forwarded(self, question_id, chat_id, message_id):
        with self.conn:
            self.conn.execute(
                "UPDATE questions SET status = 'open', manager_chat_id = ?, manager_msg_id = ? "
                "WHERE id = ?",
                (chat_id, message_id, question_id),
            )
        self.link_manager_message(chat_id, message_id, question_id)

    def link_manager_message(self, chat_id, message_id, question_id):
        with self.conn:
            self.conn.execute(
                "INSERT OR REPLACE INTO manager_links (chat_id, message_id, question_id) VALUES (?, ?, ?)",
                (chat_id, message_id, question_id),
            )

    def question_by_manager_message(self, chat_id, message_id):
        return self.conn.execute(
            "SELECT q.* FROM manager_links l JOIN questions q ON q.id = l.question_id "
            "WHERE l.chat_id = ? AND l.message_id = ?",
            (chat_id, message_id),
        ).fetchone()

    def set_answered(self, question_id, answer, now=None):
        with self.conn:
            self.conn.execute(
                "UPDATE questions SET status = 'answered', answer = ?, answered_at = ? WHERE id = ?",
                (answer, int(now or time.time()), question_id),
            )

    def sent_to_manager_since(self, user_id, since):
        return self.conn.execute(
            "SELECT COUNT(*) FROM questions "
            "WHERE user_id = ? AND status IN ('open', 'answered') AND created_at >= ?",
            (user_id, since),
        ).fetchone()[0]

    def open_questions(self, limit=15):
        return self.conn.execute(
            "SELECT * FROM questions WHERE status = 'open' ORDER BY created_at LIMIT ?", (limit,)
        ).fetchall()

    def count_open(self):
        return self.conn.execute("SELECT COUNT(*) FROM questions WHERE status = 'open'").fetchone()[0]

    def stats(self, since):
        rows = self.conn.execute(
            "SELECT status, COUNT(*) AS n FROM questions WHERE created_at >= ? GROUP BY status", (since,)
        ).fetchall()
        by_status = {r["status"]: r["n"] for r in rows}
        return {
            "total": sum(by_status.values()),
            "auto": by_status.get("auto", 0),
            "manager": by_status.get("open", 0) + by_status.get("answered", 0),
            "answered": by_status.get("answered", 0),
        }
