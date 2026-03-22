"""SQLite database for job persistence (memory feature)."""

from __future__ import annotations

import aiosqlite
from datetime import datetime, timezone
from pathlib import Path

from backend.config import DATABASE_PATH

_CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS jobs (
    id TEXT PRIMARY KEY,
    avatar_name TEXT NOT NULL,
    generation_type TEXT NOT NULL,
    outfit_name TEXT,
    outfit_description TEXT,
    extraction_mode TEXT DEFAULT 'outfit_only',
    include_accessories INTEGER DEFAULT 0,
    current_phase INTEGER DEFAULT 0,
    status TEXT DEFAULT 'created',
    progress REAL DEFAULT 0.0,
    current_step TEXT,
    prompt_json TEXT,
    reference_image_path TEXT,
    artifacts TEXT DEFAULT '{}',
    error TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
"""


async def init_db() -> None:
    """Create the database and tables if they don't exist."""
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    async with aiosqlite.connect(str(DATABASE_PATH)) as db:
        await db.execute("DROP TABLE IF EXISTS jobs")
        await db.execute(_CREATE_TABLE)
        await db.commit()


async def recover_stale_jobs() -> None:
    """Mark any jobs stuck in 'running' status as 'failed' (crash recovery)."""
    async with aiosqlite.connect(str(DATABASE_PATH)) as db:
        await db.execute(
            "UPDATE jobs SET status = 'failed', error = 'Server restarted during execution' "
            "WHERE status = 'running'"
        )
        await db.commit()


async def _get_db() -> aiosqlite.Connection:
    db = await aiosqlite.connect(str(DATABASE_PATH))
    db.row_factory = aiosqlite.Row
    return db


async def create_job(
    job_id: str,
    avatar_name: str,
    generation_type: str,
    outfit_description: str | None = None,
    reference_image_path: str | None = None,
    extraction_mode: str = "outfit_only",
    include_accessories: bool = False,
) -> dict:
    now = datetime.now(timezone.utc).isoformat()
    async with aiosqlite.connect(str(DATABASE_PATH)) as db:
        db.row_factory = aiosqlite.Row
        await db.execute(
            """INSERT INTO jobs (id, avatar_name, generation_type,
               outfit_description, reference_image_path,
               extraction_mode, include_accessories,
               status, current_phase,
               created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, 'created', 0, ?, ?)""",
            (job_id, avatar_name, generation_type,
             outfit_description, reference_image_path,
             extraction_mode, int(include_accessories),
             now, now),
        )
        await db.commit()
        cursor = await db.execute("SELECT * FROM jobs WHERE id = ?", (job_id,))
        row = await cursor.fetchone()
        return dict(row)


async def get_job(job_id: str) -> dict | None:
    async with aiosqlite.connect(str(DATABASE_PATH)) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("SELECT * FROM jobs WHERE id = ?", (job_id,))
        row = await cursor.fetchone()
        return dict(row) if row else None


async def update_job(job_id: str, **fields) -> dict | None:
    if not fields:
        return await get_job(job_id)
    fields["updated_at"] = datetime.now(timezone.utc).isoformat()
    set_clause = ", ".join(f"{k} = ?" for k in fields)
    values = list(fields.values()) + [job_id]
    async with aiosqlite.connect(str(DATABASE_PATH)) as db:
        db.row_factory = aiosqlite.Row
        await db.execute(f"UPDATE jobs SET {set_clause} WHERE id = ?", values)
        await db.commit()
        cursor = await db.execute("SELECT * FROM jobs WHERE id = ?", (job_id,))
        row = await cursor.fetchone()
        return dict(row) if row else None


async def list_jobs(limit: int = 50) -> list[dict]:
    async with aiosqlite.connect(str(DATABASE_PATH)) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM jobs ORDER BY created_at DESC LIMIT ?", (limit,)
        )
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]
