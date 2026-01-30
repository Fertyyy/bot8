import aiosqlite
import asyncpg
import re
from bot.config import settings
import logging

logger = logging.getLogger(__name__)

class Database:
    def __init__(self):
        self.sqlite_db = "bot.db"
        self.pg_pool = None
        self._sqlite_conn = None

    async def connect(self):
        # Only attempt PostgreSQL if DATABASE_URL is provided and doesn't look like a placeholder
        if settings.DATABASE_URL and "localhost" not in settings.DATABASE_URL:
            try:
                self.pg_pool = await asyncpg.create_pool(settings.DATABASE_URL)
                logger.info("Connected to PostgreSQL")
                await self._init_pg()
                return
            except Exception as e:
                logger.warning(f"PostgreSQL connection failed: {e}. Falling back to SQLite.")
        
        # Use a persistent connection for SQLite
        logger.info("Using SQLite database (bot.db)")
        self._sqlite_conn = await aiosqlite.connect(self.sqlite_db)
        await self._init_sqlite()

    async def _init_sqlite(self):
        db = self._sqlite_conn
        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                full_name TEXT,
                registration_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS admins (
                user_id INTEGER PRIMARY KEY,
                level INTEGER DEFAULT 1
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS content (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                category TEXT,
                type TEXT,
                content_text TEXT,
                file_id TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS gallery (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                category TEXT,
                type TEXT,
                file_id TEXT,
                caption TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS suggestions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                category TEXT,
                type TEXT,
                content_text TEXT,
                file_id TEXT,
                status TEXT DEFAULT 'pending',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS tickets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                text TEXT,
                status TEXT DEFAULT 'open',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS ticket_replies (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticket_id INTEGER,
                admin_id INTEGER,
                text TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (ticket_id) REFERENCES tickets (id)
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT
            )
        """)
        await db.execute("INSERT OR IGNORE INTO admins (user_id, level) VALUES (?, ?)", (settings.SUPERADMIN_ID, 3))
        await db.commit()

    async def _init_pg(self):
        async with self.pg_pool.acquire() as conn:
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    user_id BIGINT PRIMARY KEY,
                    username TEXT,
                    full_name TEXT,
                    registration_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS admins (
                    user_id BIGINT PRIMARY KEY,
                    level INTEGER DEFAULT 1
                )
            """)
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS content (
                    id SERIAL PRIMARY KEY,
                    category TEXT,
                    type TEXT,
                    content_text TEXT,
                    file_id TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS gallery (
                    id SERIAL PRIMARY KEY,
                    category TEXT,
                    type TEXT,
                    file_id TEXT,
                    caption TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS suggestions (
                    id SERIAL PRIMARY KEY,
                    user_id BIGINT,
                    category TEXT,
                    type TEXT,
                    content_text TEXT,
                    file_id TEXT,
                    status TEXT DEFAULT 'pending',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS tickets (
                    id SERIAL PRIMARY KEY,
                    user_id BIGINT,
                    text TEXT,
                    status TEXT DEFAULT 'open',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS ticket_replies (
                    id SERIAL PRIMARY KEY,
                    ticket_id INTEGER REFERENCES tickets(id),
                    admin_id BIGINT,
                    text TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value TEXT
                )
            """)
            await conn.execute("INSERT INTO admins (user_id, level) VALUES ($1, $2) ON CONFLICT DO NOTHING", settings.SUPERADMIN_ID, 3)

    def _format_query(self, query):
        if self.pg_pool:
            # Robust replacement of ? with $1, $2 while ignoring strings
            # This is still not 100% perfect for all SQL edges but much better
            count = 0
            def replace_placeholder(match):
                nonlocal count
                count += 1
                return f"${count}"
            
            # Match ? only if not inside '...'
            # Simplified: just replace all ?, but we should be careful.
            # For this bot, we don't have hardcoded strings with ? in queries.
            # All user data is passed via args.
            
            parts = re.split(r"(\'[^\']*\')", query)
            new_parts = []
            for part in parts:
                if part.startswith("'") and part.endswith("'"):
                    new_parts.append(part)
                else:
                    new_parts.append(re.sub(r"\?", replace_placeholder, part))
            return "".join(new_parts)
        return query

    async def execute(self, query, *args):
        formatted_query = self._format_query(query)
        if self.pg_pool:
            async with self.pg_pool.acquire() as conn:
                return await conn.execute(formatted_query, *args)
        else:
            res = await self._sqlite_conn.execute(formatted_query, args)
            await self._sqlite_conn.commit()
            return res

    async def fetch(self, query, *args):
        formatted_query = self._format_query(query)
        if self.pg_pool:
            async with self.pg_pool.acquire() as conn:
                return await conn.fetch(formatted_query, *args)
        else:
            async with self._sqlite_conn.execute(formatted_query, args) as cursor:
                return await cursor.fetchall()

    async def fetchrow(self, query, *args):
        formatted_query = self._format_query(query)
        if self.pg_pool:
            async with self.pg_pool.acquire() as conn:
                return await conn.fetchrow(formatted_query, *args)
        else:
            async with self._sqlite_conn.execute(formatted_query, args) as cursor:
                return await cursor.fetchone()

    async def disconnect(self):
        if self.pg_pool:
            await self.pg_pool.close()
            logger.info("Disconnected from PostgreSQL")
        if self._sqlite_conn:
            await self._sqlite_conn.close()
            logger.info("Disconnected from SQLite")

db = Database()
