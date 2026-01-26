# -*- coding: utf-8 -*-
"""Background worker for one-shot webinar reminders.

Runs in a daemon thread alongside bot polling.
Uses DB state so restarts won't lose schedules.
"""

from __future__ import annotations

import time
from datetime import datetime, date, time as dtime, timedelta
from zoneinfo import ZoneInfo

from telebot import TeleBot, types

from config import TIMEZONE
from database.database import (
    list_pending_webinars,
    mark_reminder_sent,
    mark_blocked,
    get_setting,
)
from utils.safe_telegram import safe_call


WEBINAR_LINK = "https://start.bizon365.ru/room/204385/18627ba9c8b7"

MSG_60 = (
    "🔔 Webinar boshlanishiga 1 soat qoldi!\n"
    "Bugun sizni qurilish sohasidagi eng foydali takliflar kutmoqda.\n"
    "Maxsus aksiyalar, real uy variantlari va katta chegirmalar e’lon qilinadi.\n"
    "Hamma ma’lumotlar faqat jonli efirda beriladi.\n"
    "Tayyorgarlik ko‘rib qo‘ying va imkoniyatni boy bermang!"
)

MSG_5 = (
    "🚀 Webinar boshlanishiga atigi 5 daqiqa qoldi!\n"
    "Hozir siz uchun muhim qarorlar qabul qilinadigan vaqt yaqinlashmoqda.\n"
    "Eng yaxshi takliflar va faqat ishtirokchilar uchun bonuslar bo‘ladi.\n"
    "Joyingizni egallang, efirga ulanishga tayyor turing.\n"
    "Boshlaymiz!"
)

START_CAPTION = (
    "VEBINARDA to‘g‘ri va to‘liq qatnashish uchun avval pastdagi video-qo‘llanmani ko‘ring!\n\n"
    "😎 DARSNI boshlayapmiz, hoziroq kiring!\n\n"
    "Kirish uchun pastdagi \"EFIRGA KIRISH\" tugmasini bosing👇"
)


def _parse_event_dt(event_date: str | None, chosen_time: str | None, tz: ZoneInfo) -> datetime | None:
    if not event_date or not chosen_time:
        return None
    try:
        y, m, d = [int(x) for x in event_date.split("-")]
        hh, mm = [int(x) for x in chosen_time.split(":")]
        return datetime(y, m, d, hh, mm, tzinfo=tz)
    except Exception:
        return None


def _join_kb() -> types.InlineKeyboardMarkup:
    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton("✅ EFIRGA KIRISH", url=WEBINAR_LINK))
    return kb


def _send_text(bot: TeleBot, chat_id: int, text: str) -> bool:
    def _on_blocked():
        mark_blocked(chat_id, True)

    res = safe_call(lambda: bot.send_message(chat_id, text), on_blocked=_on_blocked)
    return res is not None


def _send_start(bot: TeleBot, chat_id: int) -> bool:
    def _on_blocked():
        mark_blocked(chat_id, True)

    help_vid = get_setting("webinar_help_video")
    if help_vid:
        res = safe_call(
            lambda: bot.send_video(chat_id, help_vid, caption=START_CAPTION, reply_markup=_join_kb()),
            on_blocked=_on_blocked,
        )
        if res is not None:
            return True

    # fallback: caption only + join button
    res2 = safe_call(lambda: bot.send_message(chat_id, START_CAPTION, reply_markup=_join_kb()), on_blocked=_on_blocked)
    return res2 is not None


def reminder_loop(bot: TeleBot, *, sleep_seconds: float = 30.0) -> None:
    tz = ZoneInfo(TIMEZONE)

    while True:
        try:
            now = datetime.now(tz)

            rows = list_pending_webinars()
            for r in rows:
                uid = int(r["telegram_id"])
                event_dt = _parse_event_dt(r.get("event_date"), r.get("chosen_time"), tz)
                if not event_dt:
                    continue

                # compute thresholds
                t_60 = event_dt - timedelta(hours=1)
                t_5 = event_dt - timedelta(minutes=5)

                now_iso = now.strftime("%Y-%m-%d %H:%M:%S")

                if not int(r.get("remind_60_sent") or 0) and now >= t_60 and now < t_5:
                    if _send_text(bot, uid, MSG_60):
                        mark_reminder_sent(uid, "60", now_iso)
                    continue

                if not int(r.get("remind_5_sent") or 0) and now >= t_5 and now < event_dt:
                    if _send_text(bot, uid, MSG_5):
                        mark_reminder_sent(uid, "5", now_iso)
                    continue

                if not int(r.get("start_sent") or 0) and now >= event_dt:
                    if _send_start(bot, uid):
                        mark_reminder_sent(uid, "start", now_iso)
                    continue

        except Exception:
            # don't crash the worker
            pass

        time.sleep(sleep_seconds)
