from aiogram.types import KeyboardButton, ReplyKeyboardMarkup

main_kb = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="Score"), KeyboardButton(text="Quiz")]
    ],
    resize_keyboard=True,
)