from aiogram import Bot, Dispatcher, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.filters import CommandStart, Command
from aiogram.fsm.context import FSMContext
import random
import asyncio
from dotenv import load_dotenv
import os
from services import *
from connection import *
from keyboards import *

load_dotenv()

bot = Bot(token=os.getenv("BOT_TOKEN"))
dp = Dispatcher()

HELP = """/quiz - получить слово
/score - мои очки
/help - помощь"""

async def send_word(message: Message, telegram_id, state: FSMContext):
    words = await get_words(telegram_id)
    if not words:
        await message.answer("Не удалось загрузить слова")
        return
    data = await state.get_data()
    choices = [w for w in words if w["id"] != data.get("last_id")]
    weights = [1 / (w["correct"] + 1) ** 2 for w in choices]
    word = random.choices(choices, weights=weights)[0]

    # 1 правильный перевод + 3 неправильных
    options = random.sample([w for w in words if w["id"] != word["id"]], 3)
    options.append(word)
    random.shuffle(options)

    buttons = []
    for option in options:
        buttons.append([InlineKeyboardButton(text=option["russian"], callback_data=f"answer_{option['id']}")])

    sent = await message.answer(
        f"Как переводится слово: {word['english']}?",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons)
    )
    await state.update_data(
        word_id=word["id"], last_id=word["id"], message_id=sent.message_id,
        english=word["english"], russian=word["russian"]
    )



@dp.message(CommandStart())
async def start_bot(message: Message):
    user_tg = message.from_user
    user = await get_user(user_tg.id)
    if user:
        await message.answer(f"Welcome back {message.from_user.username}\n{HELP}", reply_markup=main_kb)
    else:
        status = await add_user(user_tg.id, user_tg.username, user_tg.full_name)
        if status:
            await message.answer(f"Welcome {message.from_user.username}\n{HELP}", reply_markup=main_kb)
        else:
            await message.answer(f"Start again")

@dp.message(Command("help"))
async def help(message: Message):
    await message.answer(HELP)

@dp.message(Command("score"))
@dp.message(F.text == "Score")
async def score(message: Message):
    user = await get_user(message.from_user.id)
    if user:
        await message.answer(f"Ваши очки: {user[0]['score']}")
    else:
        await message.answer("Сначала нажмите /start")

@dp.message(Command("quiz"))
@dp.message(F.text == "Quiz")
async def quiz(message: Message, state: FSMContext):
    user_tg = message.from_user
    user = await get_user(user_tg.id)
    if not user:
        status = await add_user(user_tg.id, user_tg.username, user_tg.full_name)
        if not status:
            await message.answer("Start again")
            return
    await send_word(message, user_tg.id, state)

@dp.callback_query(F.data.startswith("answer_"))
async def check_answer(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    # защита от повторного нажатия на старые кнопки
    if data.get("message_id") != callback.message.message_id:
        await callback.answer("Этот вопрос уже закрыт, напишите /quiz")
        return
    await state.update_data(message_id=None)
    await callback.answer()

    chosen_id = int(callback.data.split("_")[1])
    if chosen_id == data["word_id"]:
        await right_answer(callback.from_user.id, data["word_id"])
        result = "✅ Правильно! +10 очков"
    else:
        await wrong_answer(callback.from_user.id, data["word_id"])
        result = "❌ Неправильно"

    await callback.message.edit_text(f"{result}\n{data['english']} - {data['russian']}")
    await send_word(callback.message, callback.from_user.id, state)


async def main():
    await create_table()
    print("BOT IS ALIIIIIIVVEEEEE")
    await dp.start_polling(bot)

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
