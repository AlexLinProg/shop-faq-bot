from aiogram import F, Router
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

from shopbot import keyboards as kb
from shopbot import texts
from shopbot.db import Storage
from shopbot.filters import IsAdmin
from shopbot.matcher import parse_keywords

router = Router()
router.message.filter(F.chat.type == "private", IsAdmin())
router.callback_query.filter(IsAdmin())


class Edit(StatesGroup):
    answer = State()
    keywords = State()


async def show_menu(message: Message, db: Storage, edit=False):
    text = "Настройки ответов. Выберите тему:"
    markup = kb.admin_menu(db.topics())
    if edit:
        await message.edit_text(text, reply_markup=markup)
    else:
        await message.answer(text, reply_markup=markup)


@router.message(Command("admin"))
async def admin(message: Message, db: Storage, state: FSMContext):
    await state.clear()
    await show_menu(message, db)


@router.message(Command("cancel"), StateFilter("*"))
async def cancel(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("Ок, ничего не меняю.")


@router.callback_query(F.data == "admin")
async def back(call: CallbackQuery, db: Storage):
    await show_menu(call.message, db, edit=True)
    await call.answer()


@router.callback_query(kb.AdminTopicCb.filter(F.action == "show"))
async def show_topic(call: CallbackQuery, callback_data: kb.AdminTopicCb, db: Storage):
    t = db.topic(callback_data.key)
    if not t:
        await call.answer("Темы уже нет", show_alert=True)
        return
    await call.message.edit_text(texts.admin_topic(t), parse_mode="HTML", reply_markup=kb.admin_topic(t["key"]))
    await call.answer()


@router.callback_query(kb.AdminTopicCb.filter(F.action == "answer"))
async def ask_answer(call: CallbackQuery, callback_data: kb.AdminTopicCb, state: FSMContext):
    await state.set_state(Edit.answer)
    await state.update_data(key=callback_data.key)
    await call.message.answer(
        "Пришлите новый текст ответа одним сообщением. Жирный, курсив и ссылки сохранятся.\n"
        "/cancel - отмена"
    )
    await call.answer()


@router.message(Edit.answer, F.text)
async def save_answer(message: Message, db: Storage, state: FSMContext):
    key = (await state.get_data())["key"]
    db.update_topic(key, answer=message.html_text)
    await state.clear()
    await message.answer("Сохранил. Вот как это видят покупатели:")
    await message.answer(db.topic(key)["answer"], parse_mode="HTML")


@router.callback_query(kb.AdminTopicCb.filter(F.action == "keywords"))
async def ask_keywords(call: CallbackQuery, callback_data: kb.AdminTopicCb, state: FSMContext, db: Storage):
    t = db.topic(callback_data.key)
    await state.set_state(Edit.keywords)
    await state.update_data(key=callback_data.key)
    await call.message.answer(f"Сейчас: {t['keywords'] or 'пусто'}\n\n{texts.KEYWORDS_HELP}")
    await call.answer()


@router.message(Edit.keywords, F.text)
async def save_keywords(message: Message, db: Storage, state: FSMContext):
    key = (await state.get_data())["key"]
    raw = "" if message.text.strip() == "-" else message.text
    keywords = ", ".join(parse_keywords(raw))
    db.update_topic(key, keywords=keywords)
    await state.clear()
    await message.answer(f"Сохранил: {keywords}" if keywords else "Автоответ по этой теме выключен.")
