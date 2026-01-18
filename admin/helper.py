# -*- coding: utf-8 -*-
"""Admin-side helper functions: Excel export, statistics."""

from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from openpyxl import Workbook

from config import TIMEZONE
from database.database import list_registered_users, count_where


def now_tz() -> datetime:
    return datetime.now(ZoneInfo(TIMEZONE))


def build_clients_excel(out_path: Path) -> Path:
    """Create Excel file with registered users."""
    users = list_registered_users()

    wb = Workbook()
    ws = wb.active
    ws.title = "Mijozlar"

    # Headers
    ws.append(["Tartib raqami", "Nomi", "Telegram user", "Raqami"])

    for idx, u in enumerate(users, start=1):
        username = u.get("username") or ""
        if username and not str(username).startswith("@"):
            username = "@" + str(username)
        ws.append([
            idx,
            u.get("full_name") or "",
            username,
            u.get("phone") or "",
        ])

    out_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(out_path)
    return out_path


def stats_text() -> str:
    """Return formatted statistics text."""
    now = now_tz()
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    week_start = (today_start - timedelta(days=today_start.weekday()))  # Monday

    # We store timestamps as ISO strings in local timezone. Comparing strings works for ISO format.
    today_iso = today_start.strftime("%Y-%m-%d %H:%M:%S")
    week_iso = week_start.strftime("%Y-%m-%d %H:%M:%S")

    total_users = count_where("1=1")
    total_registered = count_where("is_registered = 1")
    total_blocked = count_where("is_blocked = 1")

    started_today = count_where("first_start_at >= ?", (today_iso,))
    started_week = count_where("first_start_at >= ?", (week_iso,))

    registered_today = count_where("registered_at IS NOT NULL AND registered_at >= ?", (today_iso,))
    registered_week = count_where("registered_at IS NOT NULL AND registered_at >= ?", (week_iso,))

    active_not_blocked = count_where("is_blocked = 0")

    return (
        "📊 *Statistika*\n\n"
        f"👤 Umumiy start bosganlar: *{total_users}*\n"
        f"✅ Ro'yxatdan o'tgan mijozlar: *{total_registered}*\n"
        f"🚫 Botni blok qilganlar: *{total_blocked}*\n"
        f"📬 Faol (bloklanmagan) userlar: *{active_not_blocked}*\n\n"
        f"📅 Bugun start bosganlar: *{started_today}*\n"
        f"🗓 Shu haftada start bosganlar: *{started_week}*\n"
        f"📝 Bugun ro'yxatdan o'tganlar: *{registered_today}*\n"
        f"🗂 Shu haftada ro'yxatdan o'tganlar: *{registered_week}*\n\n"
        f"🕒 Yangilangan vaqt: `{now.strftime('%Y-%m-%d %H:%M:%S')}`"
    )
