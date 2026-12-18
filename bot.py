import asyncio
import logging
import os

from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.types import KeyboardButton, Message, ReplyKeyboardMarkup

dp = Dispatcher()

ANSWERS = {
    "Доставка": "Доставляем курьером по городу за 1-2 дня, по России - СДЭК и Почтой.",
    "Оплата": "Можно оплатить картой на сайте или при получении.",
    "Возврат": "Вернуть товар можно в течение 14 дней, если он не был в использовании.",
    "Часы работы": "Работаем каждый день с 10:00 до 20:00.",
}


def main_menu():
    names = list(ANSWERS)
    rows = [
        [KeyboardButton(text=names[0]), KeyboardButton(text=names[1])],
        [KeyboardButton(text=names[2]), KeyboardButton(text=names[3])],
    ]
    return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True)


@dp.message(CommandStart())
async def start(message: Message):
    await message.answer(
        "Привет! Я бот магазина. Подскажу про доставку, оплату и возврат, "
        "а если не смогу - передам вопрос менеджеру.",
        reply_markup=main_menu(),
    )


@dp.message(F.text.in_(ANSWERS))
async def topic(message: Message):
    await message.answer(ANSWERS[message.text])


async def main():
    logging.basicConfig(level=logging.INFO)
    bot = Bot(os.environ["BOT_TOKEN"])
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
