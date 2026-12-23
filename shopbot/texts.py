from html import escape

CATALOG_BUTTON = "Каталог"
MANAGER_UNAVAILABLE = "Не получилось передать вопрос менеджеру, попробуйте чуть позже."


def price(value):
    return f"{value:,}".replace(",", " ") + " ₽"


def product_card(p):
    lines = [f"<b>{escape(p['title'])}</b>", price(p["price"])]
    if p["description"]:
        lines += ["", escape(p["description"])]
    return "\n".join(lines)


def ask_prompt(p):
    return f"Напишите вопрос про <b>{escape(p['title'])}</b> одним сообщением."


def user_label(name, username):
    return f"{name} (@{username})" if username else name


def manager_question(q, product=None, answered_by=None):
    lines = [f"<b>Вопрос #{q['id']}</b>", f"От: {escape(q['user_name'])}"]
    if product:
        lines.append(f"Товар: {escape(product['title'])}, {price(product['price'])}")
    else:
        lines.append("Товар: не выбран")
    lines += ["", escape(q["text"])]
    if answered_by:
        lines += ["", f"<i>Ответил(а): {escape(answered_by)}</i>"]
    return "\n".join(lines)


def short(text, limit=60):
    text = " ".join(text.split())
    return text if len(text) <= limit else text[: limit - 3].rstrip() + "..."


def answer_header(q):
    return f"Ответ менеджера на ваш вопрос «{escape(short(q['text']))}»:"


def admin_topic(t):
    keywords = escape(t["keywords"]) or "нет, автоответ по этой теме не сработает"
    return f"<b>{escape(t['title'])}</b>\n\n{t['answer']}\n\n<i>Ключевые слова:</i> {keywords}"


KEYWORDS_HELP = (
    "Пришлите ключевые слова через запятую. Хватит начала слова: «достав» найдёт "
    "«доставка», «доставите», «доставку». Фразу из нескольких слов бот ищет целиком.\n"
    "Чтобы отключить автоответ по теме, пришлите минус: -\n"
    "/cancel - отмена"
)
