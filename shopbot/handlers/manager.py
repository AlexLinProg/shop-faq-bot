from aiogram import Bot, F, Router
from aiogram.types import Message

from shopbot import texts
from shopbot.db import Storage
from shopbot.filters import ManagerChat

router = Router()
router.message.filter(ManagerChat())


def answer_text(message: Message):
    return message.text or message.caption or "[вложение]"


@router.message(F.reply_to_message)
async def manager_reply(message: Message, bot: Bot, db: Storage):
    q = db.question_by_manager_message(message.chat.id, message.reply_to_message.message_id)
    if not q:
        return
    await bot.send_message(q["user_id"], texts.answer_header(q), parse_mode="HTML")
    await bot.copy_message(q["user_id"], message.chat.id, message.message_id)
    db.set_answered(q["id"], answer_text(message))
    await message.reply(f"Отправил покупателю, вопрос #{q['id']} закрыт.")
