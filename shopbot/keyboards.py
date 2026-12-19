from aiogram.types import KeyboardButton, ReplyKeyboardMarkup


def main_menu(topics):
    buttons = [KeyboardButton(text=t["title"]) for t in topics]
    rows = [buttons[i:i + 2] for i in range(0, len(buttons), 2)]
    return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True)
