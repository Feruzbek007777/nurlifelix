# -*- coding: utf-8 -*-
"""Safety helpers for Telegram calls.

- Callback throttling (user clicking fast)
- Safe send/copy with retry-after handling
- Broadcast: skip blocked users

This file exists to prevent "sharmandachilik" 😄
"""

from __future__ import annotations

import re
import time
from functools import wraps
from typing import Callable, TypeVar, Any

from telebot import TeleBot
from telebot.apihelper import ApiTelegramException

from config import CALLBACK_COOLDOWN_SECONDS, BROADCAST_SLEEP_SECONDS
from database.database import mark_blocked

T = TypeVar("T")

# (user_id, key) -> last_time
_cooldown: dict[tuple[int, str], float] = {}


def throttle(key: str, seconds: float | None = None) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    """Decorator: ignore too-fast callbacks for the same user and key."""
    sec = seconds if seconds is not None else CALLBACK_COOLDOWN_SECONDS

    def deco(fn: Callable[..., Any]) -> Callable[..., Any]:
        @wraps(fn)
        def wrapper(*args, **kwargs):
            user_id: int | None = None

            # Try to extract user id from common telebot objects
            for obj in args:
                if hasattr(obj, "from_user") and getattr(obj.from_user, "id", None):
                    user_id = int(obj.from_user.id)
                    break
                if hasattr(obj, "message") and hasattr(obj.message, "from_user"):
                    user_id = int(obj.message.from_user.id)
                    break

            if user_id is None:
                return fn(*args, **kwargs)

            now = time.time()
            k = (user_id, key)
            last = _cooldown.get(k, 0.0)
            if now - last < sec:
                return None
            _cooldown[k] = now
            return fn(*args, **kwargs)

        return wrapper

    return deco


def _parse_retry_after(err: ApiTelegramException) -> int | None:
    # Often message looks like: "Too Many Requests: retry after 4"
    m = re.search(r"retry after (\d+)", str(err), re.IGNORECASE)
    if m:
        try:
            return int(m.group(1))
        except ValueError:
            return None
    return None


def safe_call(fn: Callable[[], T], *, on_blocked: Callable[[], None] | None = None) -> T | None:
    """Run Telegram API call; handle rate limit + blocked.

    Returns:
        fn result or None if failed.
    """
    try:
        return fn()
    except ApiTelegramException as e:
        # Blocked / Forbidden
        if getattr(e, "error_code", None) in (401, 403):
            if on_blocked:
                on_blocked()
            return None

        # Too many requests
        if getattr(e, "error_code", None) == 429:
            wait_s = _parse_retry_after(e) or 2
            time.sleep(wait_s)
            try:
                return fn()
            except ApiTelegramException:
                return None

        return None


def safe_delete(bot: TeleBot, chat_id: int, message_id: int) -> None:
    safe_call(lambda: bot.delete_message(chat_id, message_id))


def broadcast_copy_message(
    bot: TeleBot,
    from_chat_id: int,
    message_id: int,
    user_ids: list[int],
) -> dict[str, int]:
    """Copy one admin message to many users.

    Uses copy_message so it works for text/photo/video/document/caption, etc.

    Returns:
        dict: {sent: X, blocked: Y, failed: Z}
    """
    sent = blocked = failed = 0

    for uid in user_ids:
        was_blocked = False

        def _on_blocked(uid=uid):
            nonlocal blocked, was_blocked
            was_blocked = True
            blocked += 1
            mark_blocked(uid, True)

        res = safe_call(
            lambda uid=uid: bot.copy_message(chat_id=uid, from_chat_id=from_chat_id, message_id=message_id),
            on_blocked=_on_blocked,
        )

        if res is not None:
            sent += 1
        else:
            if not was_blocked:
                failed += 1

        time.sleep(BROADCAST_SLEEP_SECONDS)

    return {"sent": sent, "blocked": blocked, "failed": failed}
