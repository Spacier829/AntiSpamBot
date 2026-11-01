import aiosqlite
from datetime import datetime

DB_NAME = "bot_database.db"


async def init_db():
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("""
        CREATE TABLE IF NOT EXISTS stop_words (
            chat_id INTEGER,
            chat_title TEXT,
            word TEXT,
            added_at TEXT,
            added_by TEXT,
            PRIMARY KEY (chat_id, word)
        )
            """)

        await db.execute("""
        CREATE TABLE IF NOT EXISTS banned_users (
            id INTEGER PRIMARY KEY,
            chat_id INTEGER,
            user_id INTEGER,
            username TEXT,
            banned_at TEXT,
            triggered_word TEXT,
            message TEXT
        )
        """)

        await db.commit()


async def add_stop_word(chat_id: int, chat_title: str, word: str, added_by: str):
    async with aiosqlite.connect(DB_NAME) as db:
        added_at = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        await db.execute("""
        INSERT OR REPLACE INTO stop_words (chat_id, chat_title, word, added_at, added_by) 
        VALUES (?, ?, ?, ?, ?)
        """, (chat_id, chat_title, word, added_at, added_by)
                         )
        await db.commit()


async def remove_stop_word(chat_id: int, word: str) -> bool:
    async with aiosqlite.connect(DB_NAME) as db:
        cursor = await db.execute(
            "DELETE FROM stop_words WHERE chat_id = ? AND word = ?",
            (chat_id, word.lower())
        )
        await db.commit()
        return cursor.rowcount > 0


async def get_stop_words(chat_id: int) -> list[str]:
    async with aiosqlite.connect(DB_NAME) as db:
        async with db.execute(
                "SELECT word FROM stop_words WHERE chat_id = ?",
                (chat_id,)
        ) as cursor:
            rows = await cursor.fetchall()
            return [row[0] for row in rows]


async def log_banned_user(chat_id: int, user_id: int, username: str, triggered_word: str, message: str):
    async with aiosqlite.connect(DB_NAME) as db:
        banned_at = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        await db.execute("""
        INSERT INTO banned_users (chat_id, user_id, username, banned_at, triggered_word, message)
        VALUES (?, ?, ?, ?, ?, ?)""",
                         (chat_id, user_id, username, banned_at, triggered_word, message)
                         )
        await db.commit()


async def get_banned_users(chat_id: int, limit: int = 10) -> list[tuple]:
    async with aiosqlite.connect(DB_NAME) as db:
        async with db.execute(
                """
                SELECT username, banned_at, triggered_word, message 
                FROM banned_users 
                WHERE chat_id = ? 
                ORDER BY id DESC 
                LIMIT ?
                """,
                (chat_id, limit)
        ) as cursor:
            return await cursor.fetchall()
