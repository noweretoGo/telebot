from connection import connection

async def create_tables():
    con = await connection()
    try:
        await con.execute("""
            create table if not exists users (
                telegram_id BIGINT PRIMARY KEY,
                username VARCHAR(50),
                correct_answers INT NOT NULL DEFAULT 0,
                wrong_answers INT NOT NULL DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            create table if not exists words (
                id SERIAL PRIMARY KEY,
                english VARCHAR(100) NOT NULL UNIQUE,
                translation VARCHAR(100) NOT NULL
            );

            CREATE TABLE IF NOT EXISTS progress (
                user_id BIGINT REFERENCES users(telegram_id) ON DELETE CASCADE,
                word_id INT REFERENCES words(id) ON DELETE CASCADE,
                weight INT NOT NULL DEFAULT 3,
                PRIMARY KEY (user_id, word_id)
            );

            INSERT INTO words (english, translation) VALUES
                ('apple', 'яблоко'), ('river', 'река'), ('window', 'окно'),
                ('bread', 'хлеб'), ('fish', 'рыба'), ('road', 'дорога')
            ON CONFLICT (english) DO NOTHING;
        """)
    finally:
        await con.close()

async def register_user(user_id, username):
    con = await connection()
    try:
        await con.execute("""
            INSERT INTO users (telegram_id, username) VALUES ($1, $2)
            ON CONFLICT (telegram_id) DO UPDATE SET username = $2
        """, user_id, username)
    finally:
        await con.close()

async def get_quiz(user_id):
    con = await connection()
    try:
        word = await con.fetchrow("""
            SELECT w.id, w.english, w.translation
            FROM words w
            LEFT JOIN progress p ON p.word_id = w.id AND p.user_id = $1
            ORDER BY -ln(1.0 - random()) / COALESCE(p.weight, 3)
            LIMIT 1
        """, user_id)
        if word is None:
            return None, []

        wrong = await con.fetch("""
            SELECT id, translation FROM words
            WHERE id <> $1 ORDER BY random() LIMIT 3
        """, word["id"])
        return word, [word, *wrong]
    finally:
        await con.close()

async def save_answer(user_id, username, word_id, correct):
    change = -1 if correct else 3
    con = await connection()
    try:
        async with con.transaction():
            await con.execute("""
                INSERT INTO users (telegram_id, username, correct_answers, wrong_answers)
                VALUES ($1, $2, $3, $4)
                ON CONFLICT (telegram_id) DO UPDATE SET
                    correct_answers = users.correct_answers + $3,
                    wrong_answers = users.wrong_answers + $4
            """, user_id, username, int(correct), int(not correct))

            await con.execute("""
                INSERT INTO progress (user_id, word_id, weight)
                VALUES ($1, $2, 3 + $3::int)
                ON CONFLICT (user_id, word_id) DO UPDATE SET
                    weight = LEAST(15, GREATEST(1, progress.weight + $3::int))
            """, user_id, word_id, change)

        return await con.fetchrow(
            "SELECT english, translation FROM words WHERE id = $1", word_id
        )
    finally:
        await con.close()

async def get_stats(user_id):
    con = await connection()
    try:
        return await con.fetchrow(
            "SELECT correct_answers, wrong_answers FROM users WHERE telegram_id = $1",
            user_id
        )
    finally:
        await con.close()