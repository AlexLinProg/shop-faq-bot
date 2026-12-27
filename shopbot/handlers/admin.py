import io
import time

from aiogram import Bot, F, Router
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import BufferedInputFile, CallbackQuery, Message

from shopbot import keyboards as kb
from shopbot import texts
from shopbot.catalog import CatalogError, decode_upload, export_catalog, parse_catalog
from shopbot.db import Storage
from shopbot.filters import IsAdmin
from shopbot.matcher import parse_keywords

router = Router()
router.message.filter(F.chat.type == "private", IsAdmin())
router.callback_query.filter(IsAdmin())

MAX_CATALOG_SIZE = 2 * 1024 * 1024


class Edit(StatesGroup):
    answer = State()
    keywords = State()
    new_topic = State()


async def show_menu(message: Message, db: Storage, edit=False):
    week_ago = int(time.time()) - 7 * 24 * 3600
    text = texts.admin_header(db.stats(since=week_ago), db.count_open())
    markup = kb.admin_menu(db.topics(with_hidden=True))
    if edit:
        await message.edit_text(text, parse_mode="HTML", reply_markup=markup)
    else:
        await message.answer(text, parse_mode="HTML", reply_markup=markup)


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
    await call.message.edit_text(
        texts.admin_topic(t), parse_mode="HTML", reply_markup=kb.admin_topic(t["key"], t["hidden"])
    )
    await call.answer()


@router.callback_query(kb.AdminTopicCb.filter(F.action.in_({"hide", "show_topic"})))
async def toggle_topic(call: CallbackQuery, callback_data: kb.AdminTopicCb, db: Storage):
    db.set_topic_hidden(callback_data.key, callback_data.action == "hide")
    t = db.topic(callback_data.key)
    await call.message.edit_text(
        texts.admin_topic(t), parse_mode="HTML", reply_markup=kb.admin_topic(t["key"], t["hidden"])
    )
    await call.answer("Меню у покупателей обновится после /start")


@router.callback_query(F.data == "admin:add")
async def ask_new_topic(call: CallbackQuery, state: FSMContext):
    await state.set_state(Edit.new_topic)
    await call.message.answer(
        "Как назвать тему? Это будет кнопка в меню, например «Самовывоз» или «Опт».\n/cancel - отмена"
    )
    await call.answer()


@router.message(Edit.new_topic, F.text)
async def save_new_topic(message: Message, db: Storage, state: FSMContext):
    title = message.text.strip()
    if len(title) > 30 or title.startswith("/"):
        await message.answer("Название покороче, до 30 символов, и без слэша в начале.")
        return
    if db.title_taken(title) or title == texts.CATALOG_BUTTON:
        await message.answer("Такая тема уже есть, придумайте другое название.")
        return
    key = db.add_topic(title)
    await state.clear()
    await message.answer(
        texts.admin_topic(db.topic(key)) + "\n\nТеперь заполните ответ и ключевые слова. "
        "Кнопка у покупателей появится после /start.",
        parse_mode="HTML",
        reply_markup=kb.admin_topic(key),
    )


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


@router.callback_query(F.data == "admin:open")
async def open_questions(call: CallbackQuery, db: Storage):
    text = texts.open_questions(db.open_questions(), now=int(time.time()))
    await call.message.answer(text, parse_mode="HTML")
    await call.answer()


@router.callback_query(F.data == "admin:catalog")
async def catalog_file(call: CallbackQuery, db: Storage):
    products = db.products()
    data = export_catalog(products).encode("utf-8-sig")
    await call.message.answer_document(
        BufferedInputFile(data, filename="catalog.csv"),
        caption=(
            f"Сейчас в каталоге {len(products)} шт. Поправьте файл в Excel или Google Таблицах "
            "и пришлите обратно сюда, бот заменит каталог. Колонки: sku, title, price, description."
        ),
    )
    await call.answer()


@router.message(F.document)
async def catalog_upload(message: Message, bot: Bot, db: Storage):
    doc = message.document
    if not (doc.file_name or "").lower().endswith(".csv"):
        await message.answer("Каталог принимаю только в CSV.")
        return
    if doc.file_size and doc.file_size > MAX_CATALOG_SIZE:
        await message.answer("Файл слишком большой для каталога, до 2 МБ.")
        return
    buf = io.BytesIO()
    await bot.download(doc, destination=buf)
    try:
        items = parse_catalog(decode_upload(buf.getvalue()))
    except CatalogError as e:
        await message.answer(f"Каталог не обновил: {e}")
        return
    count = db.replace_catalog(items)
    await message.answer(f"Каталог обновлён, товаров: {count}.")
