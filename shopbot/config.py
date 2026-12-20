import os
from dataclasses import dataclass


@dataclass
class Config:
    bot_token: str
    manager_chat_id: int
    db_path: str = "shop.db"
    catalog_path: str = "catalog.csv"


def load_config():
    return Config(
        bot_token=os.environ["BOT_TOKEN"],
        manager_chat_id=int(os.environ["MANAGER_CHAT_ID"]),
        db_path=os.getenv("DB_PATH", "shop.db"),
        catalog_path=os.getenv("CATALOG_PATH", "catalog.csv"),
    )
