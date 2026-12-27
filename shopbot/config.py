import os
from dataclasses import dataclass

from dotenv import load_dotenv


@dataclass
class Config:
    bot_token: str
    manager_chat_id: int
    admin_ids: frozenset = frozenset()
    db_path: str = "shop.db"
    catalog_path: str = "catalog.csv"
    # часы, когда менеджер отвечает (в часовом поясе магазина)
    work_start: int = 10
    work_end: int = 20
    timezone: str = "Europe/Moscow"
    # сколько вопросов один человек может отправить менеджеру за час, 0 - без лимита
    question_limit: int = 5


def load_config():
    load_dotenv()
    return Config(
        bot_token=os.environ["BOT_TOKEN"],
        manager_chat_id=int(os.environ["MANAGER_CHAT_ID"]),
        admin_ids=frozenset(int(x) for x in os.getenv("ADMIN_IDS", "").replace(" ", "").split(",") if x),
        db_path=os.getenv("DB_PATH", "shop.db"),
        catalog_path=os.getenv("CATALOG_PATH", "catalog.csv"),
        work_start=int(os.getenv("WORK_START", "10")),
        work_end=int(os.getenv("WORK_END", "20")),
        timezone=os.getenv("TIMEZONE", "Europe/Moscow"),
        question_limit=int(os.getenv("QUESTION_LIMIT", "5")),
    )
