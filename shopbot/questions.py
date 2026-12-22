from aiogram import Bot

from shopbot import keyboards as kb
from shopbot import texts
from shopbot.config import Config
from shopbot.db import Storage


async def send_to_manager(bot: Bot, db: Storage, config: Config, question_id: int):
    q = db.question(question_id)
    product = db.product(q["product_id"]) if q["product_id"] else None
    msg = await bot.send_message(
        config.manager_chat_id,
        texts.manager_question(q, product),
        parse_mode="HTML",
        reply_markup=kb.manager_question(q["id"]),
    )
    db.set_forwarded(q["id"], msg.chat.id, msg.message_id)
