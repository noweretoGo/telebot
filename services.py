from connection import connection

WORDS = [
    ("apple", "яблоко"), ("house", "дом"), ("water", "вода"), ("book", "книга"),
    ("dog", "собака"), ("cat", "кошка"), ("tree", "дерево"), ("sun", "солнце"),
    ("school", "школа"), ("friend", "друг"), ("window", "окно"), ("table", "стол"),
    ("city", "город"), ("river", "река"), ("bread", "хлеб"), ("milk", "молоко"),
    ("car", "машина"), ("flower", "цветок"), ("night", "ночь"), ("road", "дорога")
]

async def get_user(telegram_id):
    try:
        con = await connection()
        get_user = await con.fetchrow(
            """
            select * from users
            where telegram_id = $1
            """, str(telegram_id)
        )
        return get_user
    except Exception as error:
            print (f"Error during getting user {error}")

async def add_user(telegram_id, username, full_name):
    con = await connection()
    try:
        await con.execute(
            """
            insert into users(username, full_name, telegram_id)
            values ($1, $2, $3)
            """,
            username, full_name, str(telegram_id)
        )
        return True
    except Exception as error:
        print(f"Error during adding user {error}")
        return False
    finally:
        await con.close()

async def execute(query, *args):
    try:
        con = await connection()
        await con.execute(query, *args)
        return True
    except Exception as error:
        print(f"Error: {error}")
        return False
    finally:
        await con.close()


async def fetch(query, *args):
    try:
        con = await connection()
        return await con.fetch(query, *args)
    except Exception as error:
        print(f"Error: {error}")
        return []
    finally:
        await con.close()


async def create_table():
    await execute("""
    create table if not exists users(
        telegram_id varchar(100) primary key,
        username varchar(100),
        full_name varchar(150),
        score int default 0
    );
    create table if not exists words(
        id serial primary key,
        english varchar(100) unique,
        russian varchar(100)
    );
    create table if not exists user_words(
        telegram_id varchar(100) references users(telegram_id),
        word_id int references words(id),
        correct int default 0,
        primary key (telegram_id, word_id)
    );
    """)
    for english, russian in WORDS:
        await execute(
            "insert into words(english, russian) values ($1, $2) on conflict (english) do nothing",
            english, russian
        )


async def get_user(telegram_id):
    return await fetch("select * from users where telegram_id = $1", str(telegram_id))


async def add_user(telegram_id, username, full_name):
    return await execute(
        "insert into users(telegram_id, username, full_name) values ($1, $2, $3)",
        str(telegram_id), username, full_name
    )


# все слова и сколько раз пользователь ответил на каждое правильно
async def get_words(telegram_id):
    return await fetch("""
        select words.id, words.english, words.russian,
               coalesce(user_words.correct, 0) as correct
        from words
        left join user_words
            on user_words.word_id = words.id and user_words.telegram_id = $1
    """, str(telegram_id))


async def right_answer(telegram_id, word_id):
    await execute("""
        insert into user_words(telegram_id, word_id, correct) values ($1, $2, 1)
        on conflict (telegram_id, word_id)
        do update set correct = user_words.correct + 1
    """, str(telegram_id), word_id)
    await execute("update users set score = score + 10 where telegram_id = $1", str(telegram_id))


async def wrong_answer(telegram_id, word_id):
    await execute(
        "update user_words set correct = greatest(correct - 1, 0) where telegram_id = $1 and word_id = $2",
        str(telegram_id), word_id
    )