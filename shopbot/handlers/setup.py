from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

router = Router()


@router.message(Command("id"))
async def show_ids(message: Message):
    # нужно один раз при настройке: узнать MANAGER_CHAT_ID и свой id для ADMIN_IDS
    await message.answer(
        f"id этого чата: <code>{message.chat.id}</code>\n"
        f"ваш id: <code>{message.from_user.id}</code>",
        parse_mode="HTML",
    )
