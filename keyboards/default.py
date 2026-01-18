# -*- coding: utf-8 -*-
"""Reply keyboards (default menus)."""

from telebot import types


# User main menu (2 columns x 3 rows)
BTN_PROJECT = "📌 Loyiha haqida"
BTN_PLAN = "🏠 Xonadonlar chizmasi"
BTN_PRICE = "💳 Narx va to'lov"
BTN_DOCS = "📄 Qurilish hujjatlari"
BTN_PROCESS = "🎥 Qurilish jarayoni"
BTN_ABOUT = "ℹ️ Biz haqimizda"


def user_main_menu() -> types.ReplyKeyboardMarkup:
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    kb.add(
        types.KeyboardButton(BTN_PROJECT),
        types.KeyboardButton(BTN_PLAN),
        types.KeyboardButton(BTN_PRICE),
        types.KeyboardButton(BTN_DOCS),
        types.KeyboardButton(BTN_PROCESS),
        types.KeyboardButton(BTN_ABOUT),
    )
    return kb


# Registration: request contact

def request_phone_kb() -> types.ReplyKeyboardMarkup:
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=1, one_time_keyboard=True)
    kb.add(types.KeyboardButton("📱 Raqamni ulashish", request_contact=True))
    return kb


# Admin menu
BTN_ADMIN_CLIENTS = "👥 Mijozlar"
BTN_ADMIN_STATS = "📊 Statistika"
BTN_ADMIN_BROADCAST = "📣 Xabar yuborish"
BTN_ADMIN_MAIN = "🏠 Asosiy menu"


def admin_menu() -> types.ReplyKeyboardMarkup:
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    kb.add(
        types.KeyboardButton(BTN_ADMIN_CLIENTS),
        types.KeyboardButton(BTN_ADMIN_STATS),
        types.KeyboardButton(BTN_ADMIN_BROADCAST),
        types.KeyboardButton(BTN_ADMIN_MAIN),
    )
    return kb
