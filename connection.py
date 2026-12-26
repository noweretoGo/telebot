import os

import asyncpg
from dotenv import load_dotenv

load_dotenv()


async def connection():
    return await asyncpg.connect(
        user="postgres",
        database="words_bot",
        password=os.getenv("PASSWORD_DB"),
        host="localhost",
        port=5432
    )
