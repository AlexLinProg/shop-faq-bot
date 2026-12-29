import asyncio
import logging

from aiogram import Bot, Dispatcher

from shopbot.catalog import CatalogError, parse_catalog
from shopbot.config import ConfigError, load_config
from shopbot.db import Storage
from shopbot.handlers import admin, customer, manager, setup


async def main():
    logging.basicConfig(level=logging.INFO)
    try:
        config = load_config()
    except ConfigError as e:
        logging.error("настройки: %s", e)
        return
    db = Storage(config.db_path)
    if not db.has_products():
        try:
            with open(config.catalog_path, encoding="utf-8-sig") as f:
                db.replace_catalog(parse_catalog(f.read()))
        except FileNotFoundError:
            logging.warning("нет файла %s, каталог пока пустой, загрузить можно через /admin", config.catalog_path)
        except CatalogError as e:
            logging.error("не смог прочитать %s: %s", config.catalog_path, e)
            return
    bot = Bot(config.bot_token)
    dp = Dispatcher(db=db, config=config)
    dp.include_router(setup.router)
    dp.include_router(admin.router)
    dp.include_router(manager.router)
    dp.include_router(customer.router)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
