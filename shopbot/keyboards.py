from aiogram.filters.callback_data import CallbackData
from aiogram.types import (
    ForceReply,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
)

from shopbot import texts


class ProductCb(CallbackData, prefix="p"):
    id: int


class AskCb(CallbackData, prefix="ask"):
    id: int


class EscalateCb(CallbackData, prefix="esc"):
    question_id: int


class ReplyCb(CallbackData, prefix="reply"):
    question_id: int


class TopicCb(CallbackData, prefix="t"):
    key: str


def main_menu(topics):
    buttons = [KeyboardButton(text=t["title"]) for t in topics]
    rows = [[KeyboardButton(text=texts.CATALOG_BUTTON)]]
    rows += [buttons[i:i + 2] for i in range(0, len(buttons), 2)]
    return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True)


def catalog(products):
    rows = [
        [InlineKeyboardButton(
            text=f"{p['title']} - {texts.price(p['price'])}",
            callback_data=ProductCb(id=p["id"]).pack(),
        )]
        for p in products
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def product(product_id, topics):
    buttons = [
        InlineKeyboardButton(text=t["title"], callback_data=TopicCb(key=t["key"]).pack())
        for t in topics
    ]
    rows = [[InlineKeyboardButton(text="Задать вопрос про этот товар", callback_data=AskCb(id=product_id).pack())]]
    rows += [buttons[i:i + 2] for i in range(0, len(buttons), 2)]
    rows.append([InlineKeyboardButton(text="Назад к каталогу", callback_data="catalog")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def not_helpful(question_id):
    return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(
        text="Не то, спросить менеджера",
        callback_data=EscalateCb(question_id=question_id).pack(),
    )]])


def manager_question(question_id):
    return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(
        text="Ответить", callback_data=ReplyCb(question_id=question_id).pack()
    )]])


def force_reply(placeholder):
    return ForceReply(selective=True, input_field_placeholder=placeholder)


class AdminTopicCb(CallbackData, prefix="at"):
    key: str
    action: str = "show"


def admin_menu(topics):
    rows = [
        [InlineKeyboardButton(
            text=t["title"] + (" (скрыта)" if t["hidden"] else ""),
            callback_data=AdminTopicCb(key=t["key"]).pack(),
        )]
        for t in topics
    ]
    rows.append([InlineKeyboardButton(text="+ Добавить тему", callback_data="admin:add")])
    rows.append([InlineKeyboardButton(text="Каталог (CSV)", callback_data="admin:catalog")])
    rows.append([InlineKeyboardButton(text="Вопросы без ответа", callback_data="admin:open")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def admin_topic(key, hidden=False):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Изменить ответ", callback_data=AdminTopicCb(key=key, action="answer").pack())],
        [InlineKeyboardButton(text="Ключевые слова", callback_data=AdminTopicCb(key=key, action="keywords").pack())],
        [InlineKeyboardButton(
            text="Показать покупателям" if hidden else "Скрыть тему",
            callback_data=AdminTopicCb(key=key, action="show_topic" if hidden else "hide").pack(),
        )],
        [InlineKeyboardButton(text="Назад", callback_data="admin")],
    ])
