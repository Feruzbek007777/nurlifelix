# -*- coding: utf-8 -*-
"""Inline keyboardlar."""

from __future__ import annotations

from telebot import types


def subscription_kb(channels):
    kb = types.InlineKeyboardMarkup(row_width=1)

    for i, ch in enumerate(channels, start=1):
        kb.add(types.InlineKeyboardButton(text=f"📢 Kanal {i}", url=ch.url))

    kb.add(types.InlineKeyboardButton(text="✅ Tasdiqlash", callback_data="check_sub"))
    return kb


def choose_rooms_kb(prefix: str) -> types.InlineKeyboardMarkup:
    kb = types.InlineKeyboardMarkup(row_width=2)
    kb.add(
        types.InlineKeyboardButton("2 xonali", callback_data=f"{prefix}_2"),
        types.InlineKeyboardButton("3 xonali", callback_data=f"{prefix}_3"),
    )
    kb.add(types.InlineKeyboardButton("⬅️ Ortga", callback_data=f"{prefix}_back_main"))
    return kb


def back_to_rooms_kb(prefix: str) -> types.InlineKeyboardMarkup:
    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton("⬅️ Ortga", callback_data=f"{prefix}_back_rooms"))
    return kb


def docs_menu_kb() -> types.InlineKeyboardMarkup:
    kb = types.InlineKeyboardMarkup(row_width=2)
    kb.add(
        types.InlineKeyboardButton("📄 SES", callback_data="docs_ses"),
        types.InlineKeyboardButton("🌿 Ekologiya", callback_data="docs_ekologiya"),
        types.InlineKeyboardButton("⚡ Elektr", callback_data="docs_elektr"),
        types.InlineKeyboardButton("🏛 Kadastr", callback_data="docs_kadastr"),
        types.InlineKeyboardButton("🏢 Sayxun invest", callback_data="docs_sayxun"),
    )
    kb.add(types.InlineKeyboardButton("⬅️ Ortga", callback_data="docs_back_main"))
    return kb


def back_to_docs_kb() -> types.InlineKeyboardMarkup:
    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton("⬅️ Ortga", callback_data="docs_back_menu"))
    return kb


def back_to_main_kb(tag: str = "main") -> types.InlineKeyboardMarkup:
    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton("⬅️ Ortga", callback_data=f"back_{tag}"))
    return kb


def about_kb(channel_url: str, maps_url: str, contact: str) -> types.InlineKeyboardMarkup:
    # ✅ 2x2 bo'lsin (4 ta button)
    kb = types.InlineKeyboardMarkup(row_width=2)

    btn_contact = types.InlineKeyboardButton("📞 Aloqa", url=f"https://t.me/{contact.lstrip('@')}")
    btn_maps = types.InlineKeyboardButton("📍 Joylashuv", url=maps_url)
    btn_channel = types.InlineKeyboardButton("📢 Kanal", url=channel_url)
    btn_back = types.InlineKeyboardButton("⬅️ Ortga", callback_data="about_back_main")

    kb.add(btn_contact, btn_maps)
    kb.add(btn_channel, btn_back)
    return kb


# =========================
# Webinar flow inline buttons
# =========================

def webinar_time_kb() -> types.InlineKeyboardMarkup:
    kb = types.InlineKeyboardMarkup(row_width=2)
    kb.add(
        types.InlineKeyboardButton("🕗 20:00 da", callback_data="webinar_time_20"),
        types.InlineKeyboardButton("🕘 21:00 da", callback_data="webinar_time_21"),
    )
    return kb


def webinar_ready_kb(step: int = 1) -> types.InlineKeyboardMarkup:
    data = "webinar_ready_1" if int(step) == 1 else "webinar_ready_2"
    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton("💪 TAYYORMAN", callback_data=data))
    return kb


def webinar_join_kb(url: str) -> types.InlineKeyboardMarkup:
    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton("✅ EFIRGA KIRISH", url=url))
    return kb
