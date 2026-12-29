import itertools
from datetime import datetime

from aiogram import Bot
from aiogram.client.session.base import BaseSession
from aiogram.methods import (
    AnswerCallbackQuery, CopyMessage, EditMessageReplyMarkup, EditMessageText, GetFile, SendMessage,
)
from aiogram.types import CallbackQuery, Chat, File, Message, MessageId, Update, User

BOT_USER = User(id=1000, is_bot=True, first_name="Shop")
_ids = itertools.count(500)


class FakeSession(BaseSession):
    """Вместо телеграма: запоминаем запросы и отвечаем правдоподобно."""

    def __init__(self):
        super().__init__()
        self.requests = []
        self.fail = {}  # chat_id -> исключение
        self.files = {}

    async def close(self):
        pass

    async def stream_content(self, url, headers=None, timeout=30, chunk_size=65536, raise_for_status=True):
        data = self.files[url.rsplit("/", 1)[-1]]
        yield data

    async def make_request(self, bot, method, timeout=None):
        self.requests.append(method)
        chat_id = getattr(method, "chat_id", None)
        if chat_id in self.fail:
            raise self.fail[chat_id]
        if isinstance(method, SendMessage):
            return Message(
                message_id=next(_ids), date=datetime.now(),
                chat=Chat(id=method.chat_id, type="private" if method.chat_id > 0 else "group"),
                from_user=BOT_USER, text=method.text,
            )
        if isinstance(method, CopyMessage):
            return MessageId(message_id=next(_ids))
        if isinstance(method, GetFile):
            return File(file_id=method.file_id, file_unique_id="u", file_path=method.file_id)
        if isinstance(method, (EditMessageText, EditMessageReplyMarkup, AnswerCallbackQuery)):
            return True
        return True

    def sent(self, chat_id=None, kind=SendMessage):
        return [r for r in self.requests if isinstance(r, kind) and (chat_id is None or r.chat_id == chat_id)]


def make_bot():
    session = FakeSession()
    return Bot("42:TEST", session=session), session


def user(uid, name="Аня", username="anya"):
    return User(id=uid, is_bot=False, first_name=name, username=username)


def message(uid, text=None, chat_id=None, reply_to=None, from_user=None, document=None, chat_type=None):
    chat_id = chat_id or uid
    return Message(
        message_id=next(_ids), date=datetime.now(),
        chat=Chat(id=chat_id, type=chat_type or ("private" if chat_id > 0 else "group")),
        from_user=from_user or user(uid), text=text, reply_to_message=reply_to, document=document,
    )


def update_msg(msg):
    return Update(update_id=next(_ids), message=msg)


def update_cb(uid, data, msg_chat_id=None, from_user=None):
    chat_id = msg_chat_id or uid
    msg = Message(
        message_id=next(_ids), date=datetime.now(),
        chat=Chat(id=chat_id, type="private" if chat_id > 0 else "group"),
        from_user=BOT_USER, text="...",
    )
    return Update(update_id=next(_ids), callback_query=CallbackQuery(
        id=str(next(_ids)), from_user=from_user or user(uid), chat_instance="ci", message=msg, data=data,
    ))
