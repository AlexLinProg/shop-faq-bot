import os
from dataclasses import dataclass
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from dotenv import load_dotenv


class ConfigError(Exception):
    pass


def _required(name):
    value = os.getenv(name, "").strip()
    if not value:
        raise ConfigError(f"не задан {name}, см. .env.example")
    return value


def _int(name, default):
    raw = os.getenv(name, "").strip() or str(default)
    try:
        return int(raw)
    except ValueError:
        raise ConfigError(f"{name} должен быть числом, сейчас там «{raw}»") from None


def _ids(raw):
    try:
        return frozenset(int(x) for x in raw.replace(" ", "").split(",") if x)
    except ValueError:
        raise ConfigError("ADMIN_IDS - это числовые id через запятую") from None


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
    token = _required("BOT_TOKEN")
    manager_raw = _required("MANAGER_CHAT_ID")
    try:
        manager_chat_id = int(manager_raw)
    except ValueError:
        raise ConfigError("MANAGER_CHAT_ID должен быть числом (id чата, не @username)") from None
    config = Config(
        bot_token=token,
        manager_chat_id=manager_chat_id,
        admin_ids=_ids(os.getenv("ADMIN_IDS", "")),
        db_path=os.getenv("DB_PATH", "shop.db"),
        catalog_path=os.getenv("CATALOG_PATH", "catalog.csv"),
        work_start=_int("WORK_START", 10),
        work_end=_int("WORK_END", 20),
        timezone=os.getenv("TIMEZONE", "Europe/Moscow"),
        question_limit=_int("QUESTION_LIMIT", 5),
    )
    if not (0 <= config.work_start <= 23 and 0 <= config.work_end <= 23):
        raise ConfigError("WORK_START и WORK_END - часы от 0 до 23")
    try:
        ZoneInfo(config.timezone)
    except (ZoneInfoNotFoundError, ValueError):
        raise ConfigError(f"не знаю часовой пояс {config.timezone}, пример: Europe/Moscow") from None
    return config
