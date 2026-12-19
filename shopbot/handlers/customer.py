from aiogram import F, Router
from aiogram.filters import CommandStart
from aiogram.types import Message

from shopbot.db import Storage
from shopbot.keyboards import main_menu

router = Router()


@router.message(CommandStart())
async def start(message: Message, db: Storage):
    await message.answer(
        "Привет! Я бот магазина. Подскажу про доставку, оплату и возврат, "
        "а если не смогу - передам вопрос менеджеру.",
        reply_markup=main_menu(db.topics()),
    )


@router.message(F.text)
async def topic(message: Message, db: Storage):
    row = db.topic_by_title(message.text)
    if row:
        await message.answer(row["answer"])
