from datetime import datetime
from zoneinfo import ZoneInfo


def is_working(start, end, tz, now=None):
    now = now or datetime.now(ZoneInfo(tz))
    if start == end:
        return True  # 0 и 0 = круглосуточно
    if start < end:
        return start <= now.hour < end
    # например с 20 до 2 ночи
    return now.hour >= start or now.hour < end


def after_hours_note(start):
    return f"Сейчас менеджер не на связи, ответит после {start}:00."
