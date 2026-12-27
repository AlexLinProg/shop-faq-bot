import logging
import time

from aiogram import Bot
from aiogram.exceptions import TelegramAPIError, TelegramBadRequest

from shopbot import keyboards as kb
from shopbot import texts
from shopbot.config import Config
from shopbot.db import Storage


def over_limit(db: Storage, config: Config, user_id, now=None):
    if not config.question_limit:
        return False
    since = (now or time.time()) - 60 * 60
    return db.sent_to_manager_since(user_id, since) >= config.question_limit


async def send_to_manager(bot: Bot, db: Storage, config: Config, question_id: int):
    q = db.question(question_id)
    product = db.product(q["product_id"]) if q["product_id"] else None
    try:
        msg = await bot.send_message(
            config.manager_chat_id,
            texts.manager_question(q, product),
            parse_mode="HTML",
            reply_markup=kb.manager_question(q["id"]),
        )
    except TelegramAPIError:
        # чаще всего бота не добавили в группу менеджеров или неверный MANAGER_CHAT_ID
        logging.exception("не смог отправить вопрос #%s менеджеру", q["id"])
        return False
    db.set_forwarded(q["id"], msg.chat.id, msg.message_id)
    return True


async def mark_answered(bot: Bot, db: Storage, q, answered_by):
    """Дописываем в исходный вопрос у менеджера, кто ответил, чтобы в группе не отвечали дважды."""
    if not q["manager_msg_id"]:
        return
    product = db.product(q["product_id"]) if q["product_id"] else None
    try:
        await bot.edit_message_text(
            texts.manager_question(q, product, answered_by=answered_by),
            chat_id=q["manager_chat_id"],
            message_id=q["manager_msg_id"],
            parse_mode="HTML",
            reply_markup=kb.manager_question(q["id"]),
        )
    except TelegramBadRequest as e:
        # сообщение могли удалить или текст не поменялся, это не страшно
        logging.info("не смог обновить вопрос #%s: %s", q["id"], e)
