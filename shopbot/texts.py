from html import escape

CATALOG_BUTTON = "Каталог"
HELP = (
    "Выберите тему кнопкой внизу или просто напишите вопрос своими словами. "
    "Если спрашиваете про конкретный товар, откройте его в «Каталоге» и нажмите "
    "«Задать вопрос про этот товар», менеджер сразу увидит, о чём речь.\n\n"
    "/start - главное меню"
)
TOO_MANY_QUESTIONS = (
    "Вы уже отправили менеджеру несколько вопросов за последний час. "
    "Он ответит на них, а новый вопрос можно будет задать чуть позже."
)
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
    text = f"<b>{escape(t['title'])}</b>\n\n{t['answer']}\n\n<i>Ключевые слова:</i> {keywords}"
    if t["hidden"]:
        text += "\n\n<i>Тема скрыта, покупатели её не видят.</i>"
    return text


KEYWORDS_HELP = (
    "Пришлите ключевые слова через запятую. Хватит начала слова: «достав» найдёт "
    "«доставка», «доставите», «доставку». Фразу из нескольких слов бот ищет целиком.\n"
    "Чтобы отключить автоответ по теме, пришлите минус: -\n"
    "/cancel - отмена"
)


def ago(seconds):
    minutes = int(seconds // 60)
    if minutes < 60:
        return f"{max(minutes, 1)} мин назад"
    hours = minutes // 60
    if hours < 24:
        return f"{hours} ч назад"
    return f"{hours // 24} дн назад"


def open_questions(rows, now):
    if not rows:
        return "Вопросов без ответа нет."
    parts = ["<b>Ждут ответа:</b>"]
    for q in rows:
        parts.append(
            f"\n#{q['id']}, {ago(now - q['created_at'])}, {escape(q['user_name'])}\n{escape(short(q['text'], 120))}"
        )
    parts.append("\nОтветить можно в чате менеджера, реплаем на вопрос.")
    return "\n".join(parts)


def admin_header(stats, open_count):
    lines = [
        "<b>Настройки магазина</b>",
        "",
        f"За 7 дней вопросов: {stats['total']}",
        f"Бот ответил сам: {stats['auto']}",
        f"Ушло менеджеру: {stats['manager']}, из них с ответом: {stats['answered']}",
    ]
    if open_count:
        lines.append(f"Сейчас ждут ответа: {open_count}")
    lines += ["", "Выберите тему, чтобы поправить ответ:"]
    return "\n".join(lines)
