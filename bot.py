import asyncio
import logging
import os

from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.types import KeyboardButton, Message, ReplyKeyboardMarkup

from shopbot.db import Storage

dp = Dispatcher()
db = Storage(os.getenv("DB_PATH", "shop.db"))


def main_menu():
    buttons = [KeyboardButton(text=t["title"]) for t in db.topics()]
    rows = [buttons[i:i + 2] for i in range(0, len(buttons), 2)]
    return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True)


@dp.message(CommandStart())
async def start(message: Message):
    await message.answer(
        "Привет! Я бот магазина. Подскажу про доставку, оплату и возврат, "
        "а если не смогу - передам вопрос менеджеру.",
        reply_markup=main_menu(),
    )


@dp.message(F.text)
async def topic(message: Message):
    row = db.topic_by_title(message.text)
    if row:
        await message.answer(row["answer"])


async def main():
    logging.basicConfig(level=logging.INFO)
    bot = Bot(os.environ["BOT_TOKEN"])
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
