from aiogram.filters import BaseFilter
from aiogram.types import Message

from shopbot.config import Config


class ManagerChat(BaseFilter):
    async def __call__(self, message: Message, config: Config) -> bool:
        return message.chat.id == config.manager_chat_id
