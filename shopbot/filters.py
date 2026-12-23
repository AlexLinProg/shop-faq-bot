from aiogram.filters import BaseFilter
from aiogram.types import Message

from shopbot.config import Config
from shopbot.db import Storage


class ManagerChat(BaseFilter):
    async def __call__(self, message: Message, config: Config) -> bool:
        return message.chat.id == config.manager_chat_id


class IsAdmin(BaseFilter):
    async def __call__(self, event, config: Config) -> bool:
        return event.from_user is not None and event.from_user.id in config.admin_ids


class ReplyToQuestion(BaseFilter):
    """Сообщение - реплай на вопрос в чате менеджера. Сам вопрос передаём в хендлер."""

    async def __call__(self, message: Message, db: Storage):
        if not message.reply_to_message:
            return False
        q = db.question_by_manager_message(message.chat.id, message.reply_to_message.message_id)
        return {"question": q} if q else False
