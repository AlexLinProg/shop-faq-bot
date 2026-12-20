from aiogram import F, Router
from aiogram.filters import CommandStart
from aiogram.types import CallbackQuery, Message

from shopbot import keyboards as kb
from shopbot import texts
from shopbot.db import Storage
from shopbot.matcher import find_topic

router = Router()


@router.message(CommandStart())
async def start(message: Message, db: Storage):
    db.clear_selection(message.from_user.id)
    await message.answer(
        "Привет! Я бот магазина. Подскажу про доставку, оплату и возврат, "
        "а если не смогу - передам вопрос менеджеру.",
        reply_markup=kb.main_menu(db.topics()),
    )


@router.message(F.text == texts.CATALOG_BUTTON)
async def show_catalog(message: Message, db: Storage):
    await message.answer("Выберите товар:", reply_markup=kb.catalog(db.products()))


@router.callback_query(F.data == "catalog")
async def back_to_catalog(call: CallbackQuery, db: Storage):
    await call.message.edit_text("Выберите товар:", reply_markup=kb.catalog(db.products()))
    await call.answer()


@router.callback_query(kb.ProductCb.filter())
async def show_product(call: CallbackQuery, callback_data: kb.ProductCb, db: Storage):
    p = db.product(callback_data.id)
    if not p or not p["active"]:
        await call.answer("Этого товара уже нет в каталоге", show_alert=True)
        return
    db.select_product(call.from_user.id, p["id"])
    await call.message.edit_text(
        texts.product_card(p), reply_markup=kb.product(p["id"], db.topics()), parse_mode="HTML"
    )
    await call.answer()


@router.callback_query(kb.AskCb.filter())
async def ask_about_product(call: CallbackQuery, callback_data: kb.AskCb, db: Storage):
    p = db.product(callback_data.id)
    if not p or not p["active"]:
        await call.answer("Этого товара уже нет в каталоге", show_alert=True)
        return
    db.select_product(call.from_user.id, p["id"])
    await call.message.answer(texts.ask_prompt(p), parse_mode="HTML")
    await call.answer()


@router.callback_query(kb.TopicCb.filter())
async def topic_button(call: CallbackQuery, callback_data: kb.TopicCb, db: Storage):
    row = db.topic(callback_data.key)
    if row:
        await call.message.answer(row["answer"])
    await call.answer()


@router.message(F.text)
async def free_text(message: Message, db: Storage):
    row = db.topic_by_title(message.text) or find_topic(message.text, db.topics())
    if row:
        await message.answer(row["answer"])
