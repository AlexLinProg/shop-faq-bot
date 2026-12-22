from aiogram import Bot, Router
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError
from aiogram.types import CallbackQuery, Message

from shopbot import keyboards as kb
from shopbot import texts
from shopbot.config import Config
from shopbot.db import Storage
from shopbot.filters import ManagerChat, ReplyToQuestion
from shopbot.questions import mark_answered

router = Router()
router.message.filter(ManagerChat())


def answer_text(message: Message):
    return message.text or message.caption or "[вложение]"


@router.callback_query(kb.ReplyCb.filter())
async def reply_button(call: CallbackQuery, callback_data: kb.ReplyCb, db: Storage, config: Config):
    if call.message.chat.id != config.manager_chat_id:
        await call.answer()
        return
    q = db.question(callback_data.question_id)
    if not q:
        await call.answer("Вопрос не найден", show_alert=True)
        return
    # подсказка с ForceReply: телеграм сам откроет ответ на неё, а реплай мы ловим ниже
    prompt = await call.message.answer(
        f"Ответ на вопрос #{q['id']}. Напишите его реплаем на это сообщение, можно с фото.",
        reply_markup=kb.force_reply(f"Ответ на #{q['id']}"),
    )
    db.link_manager_message(prompt.chat.id, prompt.message_id, q["id"])
    await call.answer()


@router.message(ReplyToQuestion())
async def manager_reply(message: Message, question, bot: Bot, db: Storage):
    q = question
    try:
        await bot.send_message(q["user_id"], texts.answer_header(q), parse_mode="HTML")
        await bot.copy_message(q["user_id"], message.chat.id, message.message_id)
    except (TelegramForbiddenError, TelegramBadRequest):
        await message.reply(
            "Не получилось отправить: покупатель заблокировал бота или удалил чат. "
            f"Если надо, ответьте ему сами: {q['user_name']}"
        )
        return
    db.set_answered(q["id"], answer_text(message))
    await mark_answered(bot, db, q, message.from_user.full_name)
    await message.reply(f"Отправил покупателю, вопрос #{q['id']} закрыт.")
