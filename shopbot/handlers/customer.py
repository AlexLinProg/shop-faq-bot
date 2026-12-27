from aiogram import Bot, F, Router
from aiogram.filters import Command, CommandStart
from aiogram.types import CallbackQuery, Message

from shopbot import keyboards as kb
from shopbot import texts
from shopbot.config import Config
from shopbot.db import Storage
from shopbot.hours import after_hours_note, is_working
from shopbot.matcher import find_topic
from shopbot.questions import over_limit, send_to_manager

router = Router()
router.message.filter(F.chat.type == "private")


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
    products = db.products()
    if not products:
        await message.answer("Каталог пока пустой, но можно написать вопрос, передам менеджеру.")
        return
    await message.answer("Выберите товар:", reply_markup=kb.catalog(products))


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
        await call.message.answer(row["answer"], parse_mode="HTML")
    await call.answer()


def sent_text(config: Config, short=False):
    text = "Передал вопрос менеджеру, он ответит прямо сюда." if short else (
        "Такого ответа у меня нет, передал вопрос менеджеру. Он ответит прямо сюда."
    )
    if not is_working(config.work_start, config.work_end, config.timezone):
        text += "\n" + after_hours_note(config.work_start)
    return text


@router.message(Command("help"))
async def help_(message: Message):
    await message.answer(texts.HELP)


@router.message(F.text.startswith("/"))
async def unknown_command(message: Message):
    # команды не считаем вопросами, иначе менеджеру прилетает «/settings»
    await message.answer(texts.HELP)


@router.message(F.text)
async def free_text(message: Message, bot: Bot, db: Storage, config: Config):
    row = db.topic_by_title(message.text)
    if row:
        await message.answer(row["answer"], parse_mode="HTML")
        return

    user = message.from_user
    product = db.selected_product(user.id)
    qid = db.add_question(
        user.id,
        texts.user_label(user.full_name, user.username),
        message.text,
        product_id=product["id"] if product else None,
    )
    row = find_topic(message.text, db.topics())
    if row:
        db.set_auto_answered(qid, row["key"])
        await message.answer(row["answer"], parse_mode="HTML", reply_markup=kb.not_helpful(qid))
        return

    if over_limit(db, config, user.id):
        await message.answer(texts.TOO_MANY_QUESTIONS)
        return
    if await send_to_manager(bot, db, config, qid):
        await message.answer(sent_text(config))
    else:
        await message.answer(texts.MANAGER_UNAVAILABLE)


@router.callback_query(kb.EscalateCb.filter())
async def escalate(call: CallbackQuery, callback_data: kb.EscalateCb, bot: Bot, db: Storage, config: Config):
    q = db.question(callback_data.question_id)
    if not q or q["user_id"] != call.from_user.id:
        await call.answer()
        return
    if q["status"] != "auto":
        await call.answer("Этот вопрос уже у менеджера")
        return
    if over_limit(db, config, call.from_user.id):
        await call.answer(texts.TOO_MANY_QUESTIONS, show_alert=True)
        return
    if not await send_to_manager(bot, db, config, q["id"]):
        await call.answer(texts.MANAGER_UNAVAILABLE, show_alert=True)
        return
    await call.message.edit_reply_markup(reply_markup=None)
    await call.message.answer(sent_text(config, short=True))
    await call.answer()
