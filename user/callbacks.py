# -*- coding: utf-8 -*-
"""User callback handlers (inline buttons).

Inline button callbacks are handled here.
Text messages are handled in user/text_handlers.py
"""

from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

from telebot import types

from bot import bot
from config import TIMEZONE
from database.database import upsert_user, is_registered
from keyboards.inline import (
    choose_rooms_kb,
    back_to_rooms_kb,
    docs_menu_kb,
    back_to_docs_kb,
)
from utils.safe_telegram import throttle, safe_delete
from user.helper import (
    check_subscriptions,
    PLAN_2_TEXT,
    PLAN_3_TEXT,
    PRICE_TEXT,
    plan_image,
    send_single_photo,
    docs_pdf,
    send_pdf,
)
from user.text_handlers import show_main_menu, start_registration


def _now_iso() -> str:
    return datetime.now(ZoneInfo(TIMEZONE)).strftime("%Y-%m-%d %H:%M:%S")


def _track_cb(call: types.CallbackQuery) -> None:
    try:
        upsert_user(call.from_user.id, getattr(call.from_user, "username", None), _now_iso())
    except Exception:
        pass


def _answer_cb(call: types.CallbackQuery, text: str = "", alert: bool = False) -> None:
    """Answer callback to stop Telegram 'loading...' spinner."""
    try:
        bot.answer_callback_query(call.id, text=text, show_alert=alert)
    except Exception:
        pass


# --- Subscription check ---

@bot.callback_query_handler(func=lambda c: (c.data or "") == "check_sub")
@throttle("check_sub")
def cb_subscription_check(call: types.CallbackQuery) -> None:
    _track_cb(call)

    user_id = call.from_user.id
    chat_id = call.message.chat.id

    ok, err = check_subscriptions(bot, user_id)
    if not ok:
        _answer_cb(call, err or "Avval barcha kanallarga obuna bo'ling, keyin tasdiqlang.", alert=True)
        return

    # ✅ stop loading
    _answer_cb(call, "✅ Tasdiqlandi")

    # ✅ delete subscription message
    safe_delete(bot, chat_id, call.message.message_id)

    # ✅ registered -> menu, else start registration flow (single instance)
    if is_registered(user_id):
        show_main_menu(chat_id)
    else:
        # start_registration must manage lock/next_step itself
        start_registration(chat_id, user_id)


# --- Plan (rooms) ---

@bot.callback_query_handler(func=lambda c: (c.data or "").startswith("plan_"))
@throttle("plan")
def cb_plan(call: types.CallbackQuery) -> None:
    _track_cb(call)

    if not is_registered(call.from_user.id):
        _answer_cb(call, "Avval /start bosing.", alert=True)
        return

    chat_id = call.message.chat.id
    data = call.data or ""

    if data == "plan_back_main":
        safe_delete(bot, chat_id, call.message.message_id)
        show_main_menu(chat_id)
        return

    if data in {"plan_2", "plan_3"}:
        safe_delete(bot, chat_id, call.message.message_id)
        rooms = 2 if data.endswith("2") else 3
        caption = PLAN_2_TEXT if rooms == 2 else PLAN_3_TEXT
        send_single_photo(
            bot,
            chat_id,
            plan_image(rooms),
            caption,
            reply_markup=back_to_rooms_kb("plan"),
        )
        return

    if data == "plan_back_rooms":
        safe_delete(bot, chat_id, call.message.message_id)
        bot.send_message(chat_id, "Nechi xonali uy qiziq sizga?", reply_markup=choose_rooms_kb("plan"))
        return


# --- Price (rooms) ---

@bot.callback_query_handler(func=lambda c: (c.data or "").startswith("price_"))
@throttle("price")
def cb_price(call: types.CallbackQuery) -> None:
    _track_cb(call)

    if not is_registered(call.from_user.id):
        _answer_cb(call, "Avval /start bosing.", alert=True)
        return

    chat_id = call.message.chat.id
    data = call.data or ""

    if data == "price_back_main":
        safe_delete(bot, chat_id, call.message.message_id)
        show_main_menu(chat_id)
        return

    if data in {"price_2", "price_3"}:
        safe_delete(bot, chat_id, call.message.message_id)
        rooms = 2 if data.endswith("2") else 3
        send_single_photo(
            bot,
            chat_id,
            plan_image(rooms),
            PRICE_TEXT,
            reply_markup=back_to_rooms_kb("price"),
        )
        return

    if data == "price_back_rooms":
        safe_delete(bot, chat_id, call.message.message_id)
        bot.send_message(
            chat_id,
            "Nechi xonali uy bo'yicha narx va to'lov shartlari kerak?",
            reply_markup=choose_rooms_kb("price"),
        )
        return


# --- Docs ---

@bot.callback_query_handler(func=lambda c: (c.data or "").startswith("docs_"))
@throttle("docs")
def cb_docs(call: types.CallbackQuery) -> None:
    _track_cb(call)

    if not is_registered(call.from_user.id):
        _answer_cb(call, "Avval /start bosing.", alert=True)
        return

    chat_id = call.message.chat.id
    data = call.data or ""

    if data == "docs_back_main":
        safe_delete(bot, chat_id, call.message.message_id)
        show_main_menu(chat_id)
        return

    if data == "docs_back_menu":
        safe_delete(bot, chat_id, call.message.message_id)
        bot.send_message(chat_id, "Qaysi hujjat kerak?", reply_markup=docs_menu_kb())
        return

    category_map = {
        "docs_ses": "ses",
        "docs_ekologiya": "ekologiya",
        "docs_elektr": "elektr",
        "docs_kadastr": "kadastr",
        "docs_sayxun": "sayxun",
    }

    cat = category_map.get(data)
    if cat:
        safe_delete(bot, chat_id, call.message.message_id)
        path = docs_pdf(cat)
        send_pdf(bot, chat_id, path, reply_markup=back_to_docs_kb())
        return


# --- About back button ---

@bot.callback_query_handler(func=lambda c: (c.data or "") == "about_back_main")
@throttle("about")
def cb_about_back(call: types.CallbackQuery) -> None:
    _track_cb(call)
    safe_delete(bot, call.message.chat.id, call.message.message_id)
    show_main_menu(call.message.chat.id)


# --- Generic back buttons ---

@bot.callback_query_handler(func=lambda c: (c.data or "").startswith("back_"))
@throttle("back")
def cb_back_generic(call: types.CallbackQuery) -> None:
    _track_cb(call)
    safe_delete(bot, call.message.chat.id, call.message.message_id)
    show_main_menu(call.message.chat.id)
