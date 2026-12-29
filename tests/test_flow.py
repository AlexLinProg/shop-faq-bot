"""Сценарии целиком: апдейты идут в диспетчер, а вместо телеграма фейковая сессия."""
import asyncio
from datetime import datetime

import pytest
from aiogram import Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.exceptions import TelegramForbiddenError
from aiogram.methods import CopyMessage, EditMessageText, SendDocument, SendMessage
from aiogram.types import Chat, Document, Message

from fakebot import make_bot, message, update_cb, update_msg, user
from shopbot import keyboards as kb
from shopbot import texts
from shopbot.config import Config
from shopbot.handlers import admin, customer, manager, setup

MANAGER = -100
ADMIN = 9
BUYER = 7

# роутеры в aiogram подключаются к диспетчеру один раз, поэтому диспетчер общий на все тесты
DP = Dispatcher()
DP.include_routers(setup.router, admin.router, manager.router, customer.router)


class Shop:
    def __init__(self, db, **cfg):
        cfg.setdefault("work_start", 0)
        cfg.setdefault("work_end", 0)  # круглосуточно, чтобы тесты не зависели от времени
        self.config = Config(bot_token="42:TEST", manager_chat_id=MANAGER, admin_ids=frozenset({ADMIN}), **cfg)
        self.db = db
        self.bot, self.tg = make_bot()
        self.dp = DP
        self.dp.workflow_data.update(db=db, config=self.config)
        self.dp.fsm.storage = MemoryStorage()  # состояние админки не должно переезжать между тестами

    def send(self, uid, text=None, **kw):
        asyncio.run(self.dp.feed_update(self.bot, update_msg(message(uid, text, **kw))))

    def press(self, uid, data, **kw):
        asyncio.run(self.dp.feed_update(self.bot, update_cb(uid, data, **kw)))

    def last(self, chat_id):
        return self.tg.sent(chat_id)[-1].text

    def manager_reply(self, question_id, text, manager_id=55):
        q = self.db.question(question_id)
        orig = Message(message_id=q["manager_msg_id"], date=datetime.now(),
                       chat=Chat(id=MANAGER, type="group"), text="вопрос")
        self.send(manager_id, text, chat_id=MANAGER, reply_to=orig, from_user=user(manager_id, "Олег", "oleg"))


@pytest.fixture
def shop(db):
    return Shop(db)


def test_start_menu(shop):
    shop.send(BUYER, "/start")
    buttons = [b.text for row in shop.tg.sent(BUYER)[-1].reply_markup.keyboard for b in row]
    assert buttons == ["Каталог", "Доставка", "Оплата", "Возврат", "Часы работы"]


def test_topic_by_button_text(shop):
    shop.send(BUYER, "Оплата")
    assert shop.last(BUYER) == shop.db.topic("payment")["answer"]
    assert shop.db.count_open() == 0


def test_auto_answer_then_escalate(shop):
    shop.send(BUYER, "Сколько дней идёт доставка в Казань?")
    assert shop.last(BUYER) == shop.db.topic("delivery")["answer"]
    assert shop.tg.sent(MANAGER) == []

    shop.press(BUYER, kb.EscalateCb(question_id=1).pack())
    assert "Вопрос #1" in shop.last(MANAGER)
    assert shop.db.question(1)["status"] == "open"

    shop.press(BUYER, kb.EscalateCb(question_id=1).pack())  # второй раз не дублируем
    assert len(shop.tg.sent(MANAGER)) == 1


def test_question_about_product_goes_to_manager_and_back(shop):
    shop.press(BUYER, kb.ProductCb(id=1).pack())
    shop.press(BUYER, kb.AskCb(id=1).pack())
    shop.send(BUYER, "Есть ли пуэр в наличии?")
    to_manager = shop.last(MANAGER)
    assert "Пуэр шу" in to_manager and "Есть ли пуэр в наличии?" in to_manager
    assert "передал вопрос менеджеру" in shop.last(BUYER)

    shop.manager_reply(1, "Да, есть 12 штук")
    assert "Есть ли пуэр в наличии?" in shop.last(BUYER)
    copy = shop.tg.sent(BUYER, CopyMessage)[-1]
    assert copy.from_chat_id == MANAGER
    assert shop.db.question(1)["status"] == "answered"
    edited = shop.tg.sent(MANAGER, EditMessageText)[-1]
    assert "Олег" in edited.text
    assert "закрыт" in shop.last(MANAGER)


def test_reply_button(shop):
    shop.send(BUYER, "А чайник подойдёт для улуна?")
    shop.press(55, kb.ReplyCb(question_id=1).pack(), msg_chat_id=MANAGER, from_user=user(55, "Олег"))
    prompt = shop.tg.sent(MANAGER)[-1]
    assert prompt.reply_markup.force_reply
    prompt_msg = Message(message_id=shop.db.conn.execute(
        "SELECT MAX(message_id) FROM manager_links").fetchone()[0],
        date=datetime.now(), chat=Chat(id=MANAGER, type="group"), text=prompt.text)
    shop.send(55, "Да, отлично подойдёт", chat_id=MANAGER, reply_to=prompt_msg, from_user=user(55, "Олег"))
    assert shop.db.question(1)["status"] == "answered"


def test_manager_unavailable(shop):
    shop.tg.fail[MANAGER] = TelegramForbiddenError(method=None, message="bot was kicked")
    shop.send(BUYER, "А чайник подойдёт для улуна?")
    assert shop.last(BUYER) == texts.MANAGER_UNAVAILABLE
    assert shop.db.question(1)["status"] == "new"


def test_buyer_blocked_bot(shop):
    shop.send(BUYER, "А чайник подойдёт для улуна?")
    shop.tg.fail[BUYER] = TelegramForbiddenError(method=None, message="bot was blocked by the user")
    shop.manager_reply(1, "Подойдёт")
    assert "Не получилось отправить" in shop.last(MANAGER)
    assert shop.db.question(1)["status"] == "open"


def test_commands_are_not_questions(shop):
    shop.send(BUYER, "/admin")
    shop.send(BUYER, "/settings")
    assert shop.last(BUYER) == texts.HELP
    assert shop.tg.sent(MANAGER) == []


def test_question_limit(db):
    shop = Shop(db, question_limit=2)
    for text in ["есть зелёный?", "а белый?", "а красный?"]:
        shop.send(BUYER, text)
    assert len(shop.tg.sent(MANAGER)) == 2
    assert shop.last(BUYER) == texts.TOO_MANY_QUESTIONS


def test_after_hours_note(db, monkeypatch):
    shop = Shop(db)
    monkeypatch.setattr(customer, "is_working", lambda *a: False)
    shop.send(BUYER, "есть зелёный?")
    assert "после 0:00" in shop.last(BUYER)


def test_admin_edits_answer_and_keywords(shop):
    shop.send(ADMIN, "/admin")
    assert "Доставка" in str(shop.tg.sent(ADMIN)[-1].reply_markup)

    shop.press(ADMIN, kb.AdminTopicCb(key="payment", action="answer").pack())
    shop.send(ADMIN, "Только наличными")
    assert shop.db.topic("payment")["answer"] == "Только наличными"

    shop.press(ADMIN, kb.AdminTopicCb(key="payment", action="keywords").pack())
    shop.send(ADMIN, "кэш, нал")
    shop.send(BUYER, "кэш принимаете?")
    assert shop.last(BUYER) == "Только наличными"


def test_admin_hides_and_adds_topics(shop):
    shop.press(ADMIN, kb.AdminTopicCb(key="hours", action="hide").pack())
    shop.press(ADMIN, "admin:add")
    shop.send(ADMIN, "Самовывоз")
    shop.send(BUYER, "/start")
    buttons = [b.text for row in shop.tg.sent(BUYER)[-1].reply_markup.keyboard for b in row]
    assert "Часы работы" not in buttons and "Самовывоз" in buttons


def test_admin_catalog_upload(shop):
    shop.press(ADMIN, "admin:catalog")
    assert shop.tg.sent(ADMIN, SendDocument)
    shop.tg.files["f1"] = "sku,title,price,description\ntea-01,Пуэр новый,950,\n".encode("cp1251")
    doc = Document(file_id="f1", file_unique_id="u1", file_name="cat.csv", file_size=50)
    shop.send(ADMIN, document=doc)
    assert [p["title"] for p in shop.db.products()] == ["Пуэр новый"]


def test_not_admin_cant_edit(shop):
    shop.press(BUYER, kb.AdminTopicCb(key="payment", action="answer").pack())
    shop.send(BUYER, "Взлом")
    assert shop.db.topic("payment")["answer"] != "Взлом"


def test_id_command_in_group(shop):
    shop.send(55, "/id", chat_id=MANAGER)
    assert "-100" in shop.last(MANAGER) and "55" in shop.last(MANAGER)
    assert shop.db.count_open() == 0
