from aiogram import Bot, Dispatcher
from aiogram.types import Message
from aiogram.filters import CommandStart, Command
from dotenv import load_dotenv
import os

load_dotenv()

bot = Bot(token=os.getenv("BOT_TOKEN"))
dp = Dispatcher()

@dp.message(CommandStart())
async def start(message: Message):
    await message.answer(f"Hello! I am your boter. {message.from_user.username}")

@dp.message(Command("help"))
async def help(message: Message):
    textus = """
У этого бота только 3 команды:
/start - Дарова
/help - памаги
/YEPIE - я без понятия чо она делает
"""
    await message.answer(textus)

@dp.message(Command("YEPIE"))
async def yep(message: Message):
    textus = """
Дарова норм фотка
"""
    await message.answer(textus)
    user_photos = await message.from_user.get_profile_photos(limit=1)
    if user_photos.total_count > 0:
            file_id = user_photos.photos[0][-1].file_id
            await message.answer_photo(file_id)
    else:
            await message.answer("А аватарки-то нет")

async def main():
    print("BOT IS ALIIIIIIVVEEEEE")
    await dp.start_polling(bot)

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
