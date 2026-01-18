# -*- coding: utf-8 -*-
"""SQLite database helpers."""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterable

from config import DB_PATH


def _ensure_parent_dir() -> None:
    Path(DB_PATH).parent.mkdir(parents=True, exist_ok=True)


def get_conn() -> sqlite3.Connection:
    _ensure_parent_dir()
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    conn = get_conn()
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            telegram_id INTEGER PRIMARY KEY,
            username TEXT,
            full_name TEXT,
            phone TEXT,
            first_start_at TEXT,
            last_activity_at TEXT,
            registered_at TEXT,
            is_registered INTEGER DEFAULT 0,
            is_blocked INTEGER DEFAULT 0
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT
        )
        """
    )

    conn.commit()
    conn.close()


def upsert_user(
    telegram_id: int,
    username: str | None,
    now_iso: str,
) -> None:
    """Insert user on first contact; update username and last_activity always."""
    conn = get_conn()
    cur = conn.cursor()

    # Insert if not exists
    cur.execute(
        """
        INSERT OR IGNORE INTO users (telegram_id, username, first_start_at, last_activity_at)
        VALUES (?, ?, ?, ?)
        """,
        (telegram_id, username, now_iso, now_iso),
    )

    # Update last activity + username (keep older username if new is empty)
    cur.execute(
        """
        UPDATE users
        SET last_activity_at = ?,
            username = COALESCE(NULLIF(?, ''), username)
        WHERE telegram_id = ?
        """,
        (now_iso, username or "", telegram_id),
    )

    conn.commit()
    conn.close()


def set_registration(
    telegram_id: int,
    full_name: str,
    phone: str,
    registered_at_iso: str,
) -> None:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        UPDATE users
        SET full_name = ?, phone = ?, registered_at = ?, is_registered = 1
        WHERE telegram_id = ?
        """,
        (full_name, phone, registered_at_iso, telegram_id),
    )
    conn.commit()
    conn.close()


def is_registered(telegram_id: int) -> bool:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT is_registered FROM users WHERE telegram_id = ?", (telegram_id,))
    row = cur.fetchone()
    conn.close()
    return bool(row and row[0] == 1)


def mark_blocked(telegram_id: int, blocked: bool = True) -> None:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "UPDATE users SET is_blocked = ? WHERE telegram_id = ?",
        (1 if blocked else 0, telegram_id),
    )
    conn.commit()
    conn.close()


def iter_active_users() -> Iterable[int]:
    """Users who have started the bot (in DB) and are not blocked."""
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT telegram_id FROM users WHERE is_blocked = 0")
    rows = cur.fetchall()
    conn.close()
    for r in rows:
        yield int(r[0])


def list_registered_users() -> list[dict[str, Any]]:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT telegram_id, username, full_name, phone, registered_at
        FROM users
        WHERE is_registered = 1
        ORDER BY registered_at IS NULL, registered_at DESC
        """
    )
    rows = cur.fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_setting(key: str) -> str | None:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT value FROM settings WHERE key = ?", (key,))
    row = cur.fetchone()
    conn.close()
    return str(row[0]) if row and row[0] is not None else None


def set_setting(key: str, value: str) -> None:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO settings (key, value) VALUES (?, ?)
        ON CONFLICT(key) DO UPDATE SET value = excluded.value
        """,
        (key, value),
    )
    conn.commit()
    conn.close()


def count_where(where_sql: str, params: tuple = ()) -> int:
    conn = get_conn()
    cur = conn.cursor()
    q = f"SELECT COUNT(1) FROM users WHERE {where_sql}"
    cur.execute(q, params)
    row = cur.fetchone()
    conn.close()
    return int(row[0]) if row else 0
