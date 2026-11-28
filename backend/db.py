"""SQLite persistence layer.

The schema keeps the seven documented tables and applies small, idempotent
column migrations on startup so an older database file can still be opened.
All access is asynchronous through aiosqlite.
"""

from __future__ import annotations

import json
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, AsyncIterator, Iterable, Sequence

import aiosqlite


SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE COLLATE NOCASE,
    email TEXT NOT NULL UNIQUE COLLATE NOCASE,
    password_hash TEXT NOT NULL,
    password_salt TEXT NOT NULL,
    full_name TEXT NOT NULL DEFAULT '',
    phone TEXT NOT NULL DEFAULT '',
    reset_code_hash TEXT NOT NULL DEFAULT '',
    reset_expires REAL NOT NULL DEFAULT 0,
    created_at REAL NOT NULL,
    updated_at REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS sessions (
    token TEXT PRIMARY KEY,
    user_id INTEGER NOT NULL,
    created_at REAL NOT NULL,
    expires_at REAL NOT NULL,
    revoked INTEGER NOT NULL DEFAULT 0,
    user_agent TEXT NOT NULL DEFAULT '',
    ip_address TEXT NOT NULL DEFAULT '',
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS audio_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    filename TEXT NOT NULL,
    stored_name TEXT NOT NULL,
    stored_path TEXT NOT NULL,
    source TEXT NOT NULL DEFAULT 'upload',
    mime_type TEXT NOT NULL DEFAULT '',
    size_bytes INTEGER NOT NULL DEFAULT 0,
    duration_seconds REAL NOT NULL DEFAULT 0,
    title TEXT NOT NULL DEFAULT '',
    created_at REAL NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS jobs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    audio_id INTEGER NOT NULL,
    user_id INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'queued',
    stage TEXT NOT NULL DEFAULT 'queued',
    progress INTEGER NOT NULL DEFAULT 0,
    error TEXT NOT NULL DEFAULT '',
    warnings_json TEXT NOT NULL DEFAULT '[]',
    created_at REAL NOT NULL,
    started_at REAL,
    completed_at REAL,
    FOREIGN KEY (audio_id) REFERENCES audio_records(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS analysis_results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    job_id INTEGER NOT NULL UNIQUE,
    transcript TEXT NOT NULL DEFAULT '',
    language TEXT NOT NULL DEFAULT 'unknown',
    speech_segments_json TEXT NOT NULL DEFAULT '[]',
    speakers_json TEXT NOT NULL DEFAULT '{}',
    sound_events_json TEXT NOT NULL DEFAULT '{}',
    music_json TEXT NOT NULL DEFAULT '{}',
    acoustic_json TEXT NOT NULL DEFAULT '{}',
    sources_json TEXT NOT NULL DEFAULT '{}',
    context_json TEXT NOT NULL DEFAULT '{}',
    risk_json TEXT NOT NULL DEFAULT '{}',
    warnings_json TEXT NOT NULL DEFAULT '[]',
    engine_json TEXT NOT NULL DEFAULT '{}',
    created_at REAL NOT NULL,
    FOREIGN KEY (job_id) REFERENCES jobs(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS emergency_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    result_id INTEGER NOT NULL,
    job_id INTEGER NOT NULL,
    user_id INTEGER NOT NULL,
    risk_score INTEGER NOT NULL DEFAULT 0,
    severity TEXT NOT NULL DEFAULT 'PEACEFUL',
    category TEXT NOT NULL DEFAULT 'General',
    factors_json TEXT NOT NULL DEFAULT '[]',
    evidence_json TEXT NOT NULL DEFAULT '[]',
    reasoning TEXT NOT NULL DEFAULT '',
    recommended_response TEXT NOT NULL DEFAULT '',
    notification_mode TEXT NOT NULL DEFAULT 'simulation',
    notification_status TEXT NOT NULL DEFAULT 'not_sent',
    notification_log_json TEXT NOT NULL DEFAULT '[]',
    acknowledged INTEGER NOT NULL DEFAULT 0,
    created_at REAL NOT NULL,
    updated_at REAL NOT NULL,
    FOREIGN KEY (result_id) REFERENCES analysis_results(id) ON DELETE CASCADE,
    FOREIGN KEY (job_id) REFERENCES jobs(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS user_settings (
    user_id INTEGER PRIMARY KEY,
    notification_mode TEXT NOT NULL DEFAULT 'simulation',
    email_enabled INTEGER NOT NULL DEFAULT 1,
    sms_enabled INTEGER NOT NULL DEFAULT 0,
    voice_enabled INTEGER NOT NULL DEFAULT 0,
    email_recipient TEXT NOT NULL DEFAULT '',
    sms_recipient TEXT NOT NULL DEFAULT '',
    voice_recipient TEXT NOT NULL DEFAULT '',
    auto_notify_severity TEXT NOT NULL DEFAULT 'WARNING',
    theme TEXT NOT NULL DEFAULT 'dark',
    created_at REAL NOT NULL,
    updated_at REAL NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_sessions_user ON sessions(user_id);
CREATE INDEX IF NOT EXISTS idx_audio_user ON audio_records(user_id);
CREATE INDEX IF NOT EXISTS idx_jobs_user ON jobs(user_id);
CREATE INDEX IF NOT EXISTS idx_jobs_audio ON jobs(audio_id);
CREATE INDEX IF NOT EXISTS idx_results_job ON analysis_results(job_id);
CREATE INDEX IF NOT EXISTS idx_events_user ON emergency_events(user_id);
CREATE INDEX IF NOT EXISTS idx_events_job ON emergency_events(job_id);
"""


MIGRATIONS: dict[str, dict[str, str]] = {
    "users": {
        "full_name": "TEXT NOT NULL DEFAULT ''",
        "phone": "TEXT NOT NULL DEFAULT ''",
        "reset_code_hash": "TEXT NOT NULL DEFAULT ''",
        "reset_expires": "REAL NOT NULL DEFAULT 0",
    },
    "sessions": {
        "revoked": "INTEGER NOT NULL DEFAULT 0",
        "user_agent": "TEXT NOT NULL DEFAULT ''",
        "ip_address": "TEXT NOT NULL DEFAULT ''",
    },
    "jobs": {
        "stage": "TEXT NOT NULL DEFAULT 'queued'",
        "warnings_json": "TEXT NOT NULL DEFAULT '[]'",
    },
    "analysis_results": {
        "warnings_json": "TEXT NOT NULL DEFAULT '[]'",
        "engine_json": "TEXT NOT NULL DEFAULT '{}'",
    },
    "emergency_events": {
        "acknowledged": "INTEGER NOT NULL DEFAULT 0",
    },
    "user_settings": {
        "auto_notify_severity": "TEXT NOT NULL DEFAULT 'WARNING'",
        "theme": "TEXT NOT NULL DEFAULT 'dark'",
    },
}


class Database:
    """Small async wrapper around a SQLite file."""

    def __init__(self, path: str | Path):
        self.path = Path(path)

    async def connect(self) -> aiosqlite.Connection:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        connection = await aiosqlite.connect(str(self.path), timeout=30)
        connection.row_factory = aiosqlite.Row
        await connection.execute("PRAGMA foreign_keys = ON")
        await connection.execute("PRAGMA journal_mode = WAL")
        await connection.execute("PRAGMA busy_timeout = 30000")
        return connection

    @asynccontextmanager
    async def connection(self) -> AsyncIterator[aiosqlite.Connection]:
        connection = await self.connect()
        try:
            yield connection
        finally:
            await connection.close()

    async def initialize(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        async with self.connection() as connection:
            await connection.executescript(SCHEMA)
            await connection.commit()
            await self._apply_migrations(connection)
            await connection.commit()

    async def _apply_migrations(self, connection: aiosqlite.Connection) -> None:
        for table, columns in MIGRATIONS.items():
            cursor = await connection.execute(f"PRAGMA table_info({table})")
            existing = {row["name"] for row in await cursor.fetchall()}
            for name, definition in columns.items():
                if name not in existing:
                    await connection.execute(
                        f"ALTER TABLE {table} ADD COLUMN {name} {definition}"
                    )

    async def execute(
        self,
        sql: str,
        params: Sequence[Any] | None = None,
        *,
        commit: bool = True,
    ) -> int:
        async with self.connection() as connection:
            cursor = await connection.execute(sql, params or ())
            if commit:
                await connection.commit()
            lastrowid = cursor.lastrowid or 0
            await cursor.close()
            return int(lastrowid)

    async def executemany(
        self,
        sql: str,
        rows: Iterable[Sequence[Any]],
        *,
        commit: bool = True,
    ) -> None:
        async with self.connection() as connection:
            await connection.executemany(sql, rows)
            if commit:
                await connection.commit()

    async def fetchone(
        self, sql: str, params: Sequence[Any] | None = None
    ) -> dict[str, Any] | None:
        async with self.connection() as connection:
            cursor = await connection.execute(sql, params or ())
            row = await cursor.fetchone()
            await cursor.close()
            return dict(row) if row else None

    async def fetchall(
        self, sql: str, params: Sequence[Any] | None = None
    ) -> list[dict[str, Any]]:
        async with self.connection() as connection:
            cursor = await connection.execute(sql, params or ())
            rows = await cursor.fetchall()
            await cursor.close()
            return [dict(row) for row in rows]

    async def scalar(
        self, sql: str, params: Sequence[Any] | None = None
    ) -> Any:
        row = await self.fetchone(sql, params)
        if not row:
            return None
        return next(iter(row.values()))


def load_json(value: str | None, default: Any) -> Any:
    if not value:
        return default
    try:
        return json.loads(value)
    except (TypeError, ValueError):
        return default


def dump_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))
