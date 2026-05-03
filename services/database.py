import hashlib
import aiosqlite
from datetime import datetime
from config import settings


async def init_db() -> None:
    async with aiosqlite.connect(settings.db_path) as db:
        await db.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                user_id   INTEGER PRIMARY KEY,
                username  TEXT,
                first_seen DATETIME DEFAULT CURRENT_TIMESTAMP,
                last_activity DATETIME,
                total_tzs INTEGER DEFAULT 0,
                preferred_text_model TEXT,
                preferred_image_model TEXT
            );

            CREATE TABLE IF NOT EXISTS technical_specs (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id    INTEGER,
                title      TEXT,
                content    TEXT NOT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(user_id) REFERENCES users(user_id)
            );

            CREATE TABLE IF NOT EXISTS generation_logs (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id_hash TEXT NOT NULL,
                type         TEXT CHECK(type IN ('tz','image','video','audit','deploy')),
                model_used   TEXT,
                success      BOOLEAN,
                tokens_used  INTEGER,
                created_at   DATETIME DEFAULT CURRENT_TIMESTAMP
            );
        """)
        await db.commit()


def _hash_uid(user_id: int) -> str:
    return hashlib.sha256(str(user_id).encode()).hexdigest()


async def upsert_user(user_id: int, username: str | None) -> None:
    now = datetime.utcnow().isoformat()
    async with aiosqlite.connect(settings.db_path) as db:
        await db.execute(
            """
            INSERT INTO users (user_id, username, first_seen, last_activity)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                username = excluded.username,
                last_activity = excluded.last_activity
            """,
            (user_id, username, now, now),
        )
        await db.commit()


async def save_tz(user_id: int, title: str, content: str) -> None:
    async with aiosqlite.connect(settings.db_path) as db:
        await db.execute(
            "INSERT INTO technical_specs (user_id, title, content) VALUES (?, ?, ?)",
            (user_id, title, content),
        )
        await db.execute(
            "UPDATE users SET total_tzs = total_tzs + 1 WHERE user_id = ?",
            (user_id,),
        )
        # Keep only last 5 TZs per user
        await db.execute(
            """
            DELETE FROM technical_specs
            WHERE user_id = ? AND id NOT IN (
                SELECT id FROM technical_specs
                WHERE user_id = ?
                ORDER BY created_at DESC
                LIMIT 5
            )
            """,
            (user_id, user_id),
        )
        await db.commit()


async def get_user_tzs(user_id: int) -> list[dict]:
    async with aiosqlite.connect(settings.db_path) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT id, title, content, created_at FROM technical_specs WHERE user_id = ? ORDER BY created_at DESC LIMIT 5",
            (user_id,),
        ) as cursor:
            rows = await cursor.fetchall()
            return [dict(r) for r in rows]


async def get_user_models(user_id: int) -> dict:
    async with aiosqlite.connect(settings.db_path) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT preferred_text_model, preferred_image_model FROM users WHERE user_id = ?",
            (user_id,),
        ) as cursor:
            row = await cursor.fetchone()
            return dict(row) if row else {}


async def set_user_model(user_id: int, model_type: str, model_name: str) -> None:
    col = "preferred_text_model" if model_type == "text" else "preferred_image_model"
    async with aiosqlite.connect(settings.db_path) as db:
        await db.execute(f"UPDATE users SET {col} = ? WHERE user_id = ?", (model_name, user_id))
        await db.commit()


async def log_generation(
    user_id: int,
    gen_type: str,
    model_used: str,
    success: bool,
    tokens_used: int = 0,
) -> None:
    async with aiosqlite.connect(settings.db_path) as db:
        await db.execute(
            "INSERT INTO generation_logs (user_id_hash, type, model_used, success, tokens_used) VALUES (?, ?, ?, ?, ?)",
            (_hash_uid(user_id), gen_type, model_used, success, tokens_used),
        )
        await db.commit()


async def get_stats() -> dict:
    async with aiosqlite.connect(settings.db_path) as db:
        async with db.execute("SELECT COUNT(*) FROM users") as c:
            total_users = (await c.fetchone())[0]
        async with db.execute("SELECT COUNT(*) FROM generation_logs") as c:
            total_gens = (await c.fetchone())[0]
        async with db.execute("SELECT COUNT(*) FROM generation_logs WHERE success = 1") as c:
            successful = (await c.fetchone())[0]
        async with db.execute("SELECT SUM(tokens_used) FROM generation_logs") as c:
            total_tokens = (await c.fetchone())[0] or 0
        async with db.execute(
            "SELECT type, COUNT(*) as cnt FROM generation_logs GROUP BY type ORDER BY cnt DESC LIMIT 5"
        ) as c:
            by_type = await c.fetchall()
        return {
            "total_users": total_users,
            "total_generations": total_gens,
            "successful_generations": successful,
            "total_tokens": total_tokens,
            "by_type": [{"type": r[0], "count": r[1]} for r in by_type],
        }
