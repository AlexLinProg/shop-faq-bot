import asyncio
import logging
import os

from aiogram import Bot, Dispatcher

from shopbot.catalog import parse_catalog
from shopbot.db import Storage
from shopbot.handlers import customer


async def main():
    logging.basicConfig(level=logging.INFO)
    db = Storage(os.getenv("DB_PATH", "shop.db"))
    if not db.has_products():
        with open(os.getenv("CATALOG_PATH", "catalog.csv"), encoding="utf-8") as f:
            db.replace_catalog(parse_catalog(f.read()))
    bot = Bot(os.environ["BOT_TOKEN"])
    dp = Dispatcher(db=db)
    dp.include_router(customer.router)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
