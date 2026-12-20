from html import escape

CATALOG_BUTTON = "Каталог"


def price(value):
    return f"{value:,}".replace(",", " ") + " ₽"


def product_card(p):
    lines = [f"<b>{escape(p['title'])}</b>", price(p["price"])]
    if p["description"]:
        lines += ["", escape(p["description"])]
    return "\n".join(lines)


def ask_prompt(p):
    return f"Напишите вопрос про <b>{escape(p['title'])}</b> одним сообщением."
