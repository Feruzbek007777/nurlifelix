# -*- coding: utf-8 -*-
"""Bot loader: creates TeleBot, registers handlers."""

from __future__ import annotations

import logging
import threading
from pathlib import Path

import telebot

from config import BOT_TOKEN
from database.database import init_db
from utils.reminder_worker import reminder_loop


# --- logging ---
LOG_DIR = Path(__file__).resolve().parent / "logs"
LOG_DIR.mkdir(exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    handlers=[
        logging.FileHandler(LOG_DIR / "bot.log", encoding="utf-8"),
        logging.StreamHandler(),
    ],
)
logger = logging.getLogger("bot")


# --- init DB ---
init_db()


# --- create bot ---
bot = telebot.TeleBot(BOT_TOKEN, parse_mode=None)


# --- register handlers ---
# Import modules that attach handlers to `bot`.
from user import text_handlers as _user_text_handlers  # noqa: F401
from user import callbacks as _user_callbacks  # noqa: F401
from admin import text_handlers as _admin_text_handlers  # noqa: F401
from admin import callbacks as _admin_callbacks  # noqa: F401


def run() -> None:
    # Background reminders worker (daemon)
    try:
        t = threading.Thread(target=reminder_loop, args=(bot,), daemon=True)
        t.start()
        logger.info("Reminder worker started")
    except Exception:
        logger.exception("Failed to start reminder worker")

    logger.info("Bot started polling")
    bot.infinity_polling(skip_pending=True, timeout=30, long_polling_timeout=30)
