from datetime import datetime

import pytest

from shopbot import config as cfg
from shopbot.hours import is_working


def at(hour):
    return datetime(2026, 3, 2, hour, 30)


def test_working_hours():
    assert is_working(10, 20, "Europe/Moscow", at(10))
    assert not is_working(10, 20, "Europe/Moscow", at(20))
    assert not is_working(10, 20, "Europe/Moscow", at(3))


def test_working_hours_over_midnight():
    assert is_working(20, 2, "Europe/Moscow", at(23))
    assert is_working(20, 2, "Europe/Moscow", at(1))
    assert not is_working(20, 2, "Europe/Moscow", at(12))


def test_round_the_clock():
    assert all(is_working(0, 0, "Europe/Moscow", at(h)) for h in range(24))


@pytest.fixture
def env(monkeypatch):
    monkeypatch.setattr(cfg, "load_dotenv", lambda: None)  # чтобы не подхватить настройки с машины
    for name in ("BOT_TOKEN", "MANAGER_CHAT_ID", "ADMIN_IDS", "WORK_START", "WORK_END", "TIMEZONE", "QUESTION_LIMIT"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("BOT_TOKEN", "42:TEST")
    monkeypatch.setenv("MANAGER_CHAT_ID", "-100")
    return monkeypatch


def test_load_config(env):
    env.setenv("ADMIN_IDS", "1, 2,")
    c = cfg.load_config()
    assert c.manager_chat_id == -100
    assert c.admin_ids == {1, 2}
    assert (c.work_start, c.work_end, c.question_limit) == (10, 20, 5)


@pytest.mark.parametrize("name, value, error", [
    ("BOT_TOKEN", "", "BOT_TOKEN"),
    ("MANAGER_CHAT_ID", "@shop_managers", "MANAGER_CHAT_ID"),
    ("ADMIN_IDS", "1,abc", "ADMIN_IDS"),
    ("WORK_END", "25", "WORK_END"),
    ("QUESTION_LIMIT", "много", "QUESTION_LIMIT"),
    ("TIMEZONE", "Mars/Base", "Mars/Base"),
])
def test_config_errors(env, name, value, error):
    env.setenv(name, value)
    with pytest.raises(cfg.ConfigError, match=error):
        cfg.load_config()
