# -*- coding: utf-8 -*-
"""User callback handlers (inline buttons)."""

from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

from telebot import types

from bot import bot
from config import TIMEZONE
from database.database import upsert_user, is_registered, set_registration
from keyboards.default import user_main_menu
from keyboards.inline import (
    choose_rooms_kb,
    back_to_rooms_kb,
    docs_menu_kb,
    back_to_docs_kb,
)
from utils.safe_telegram import throttle, safe_delete
from user.helper import (
    check_subscriptions,
    is_valid_name,
    normalize_phone,
    PLAN_2_TEXT,
    PLAN_3_TEXT,
    PRICE_TEXT,
    plan_image,
    send_single_photo,
    docs_pdf,
    send_pdf,
)
from user.text_handlers import ask_name, ask_phone, show_main_menu

# ✅ LOOP bo'lmasligi uchun "registration lock"
REG_LOCK: set[int] = set()


def _now_iso() -> str:
    return datetime.now(ZoneInfo(TIMEZONE)).strftime("%Y-%m-%d %H:%M:%S")


def _track_cb(call: types.CallbackQuery) -> None:
    try:
        upsert_user(call.from_user.id, getattr(call.from_user, "username", None), _now_iso())
    except Exception:
        pass


# ✅ MUHIM: inline.py'da callback_data="check_sub" bo'lgani uchun shu bo'lishi shart
@bot.callback_query_handler(func=lambda c: c.data == "check_sub")
@throttle("check_sub")
def cb_subscription_check(call: types.CallbackQuery) -> None:
    _track_cb(call)

    user_id = call.from_user.id
    chat_id = call.message.chat.id

    # ✅ loading turib qolmasin
    try:
        bot.answer_callback_query(call.id)
    except Exception:
        pass

    ok, err = check_subscriptions(bot, user_id)
    if not ok:
        # ✅ obuna bo'lmagan bo'lsa alert
        try:
            bot.answer_callback_query(
                call.id,
                err or "Avval barcha kanallarga obuna bo'ling, keyin tasdiqlang.",
                show_alert=True,
            )
        except Exception:
            pass
        return

    # ✅ TASDIQLANDI -> kanal ro'yxati xabarini o'chiramiz
    safe_delete(bot, chat_id, call.message.message_id)

    # ✅ allaqachon ro'yxatdan o'tgan bo'lsa, menyu
    if is_registered(user_id):
        show_main_menu(chat_id)
        return

    # ✅ registration allaqachon boshlangan bo'lsa - qayta boshlamaymiz
    if user_id in REG_LOCK:
        bot.send_message(chat_id, "📝 Ro'yxatdan o'tish jarayoni allaqachon boshlangan. Iltimos, ismingizni kiriting.")
        return

    # ✅ lock qo'yamiz (ko'p marta bosib yuborsa ham bitta jarayon)
    REG_LOCK.add(user_id)

    # Start registration
    msg = ask_name(chat_id)
    bot.register_next_step_handler(msg, _step_name)


def _step_name(message: types.Message) -> None:
    txt = (message.text or "").strip()

    # ✅ Komanda yozilsa jarayonni to'xtatamiz (lock yechiladi)
    if txt.startswith("/"):
        REG_LOCK.discard(message.from_user.id)

        cmd = txt.split()[0].lower()
        if cmd == "/start":
            from user.text_handlers import cmd_start  # lokal import (cycle bo'lmasin)
            cmd_start(message)
            return
        if cmd == "/admin":
            from admin.text_handlers import cmd_admin
            cmd_admin(message)
            return

        msg = bot.send_message(message.chat.id, "Ismingizni kiriting (kamida 4 ta harf):")
        bot.register_next_step_handler(msg, _step_name)
        return

    if not txt or not is_valid_name(txt):
        msg = bot.send_message(message.chat.id, "Ism noto'g'ri. Kamida 4 ta harf kiriting:")
        bot.register_next_step_handler(msg, _step_name)
        return

    name = txt
    msg = ask_phone(message.chat.id)
    bot.register_next_step_handler(msg, lambda m, name=name: _step_phone(m, name))


def _step_phone(message: types.Message, full_name: str) -> None:
    txt = (message.text or "").strip()

    # ✅ Komanda yozilsa jarayonni to'xtatamiz (lock yechiladi)
    if txt.startswith("/"):
        REG_LOCK.discard(message.from_user.id)

        cmd = txt.split()[0].lower()
        if cmd == "/start":
            from user.text_handlers import cmd_start
            cmd_start(message)
            return
        if cmd == "/admin":
            from admin.text_handlers import cmd_admin
            cmd_admin(message)
            return

        bot.send_message(message.chat.id, "Telefon raqam kiriting.")
        msg = ask_phone(message.chat.id)
        bot.register_next_step_handler(msg, lambda m, name=full_name: _step_phone(m, name))
        return

    phone = None
    if message.content_type == "contact" and message.contact:
        phone = normalize_phone(message.contact.phone_number)
    elif txt:
        phone = normalize_phone(txt)

    if not phone:
        bot.send_message(
            message.chat.id,
            "Raqam noto'g'ri. Iltimos '📱 Raqamni ulashish' tugmasi orqali yuboring yoki +998901234567 formatda kiriting.",
        )
        msg = ask_phone(message.chat.id)
        bot.register_next_step_handler(msg, lambda m, name=full_name: _step_phone(m, name))
        return

    # Save registration
    try:
        set_registration(message.from_user.id, full_name, phone, _now_iso())
    except Exception:
        bot.send_message(message.chat.id, "Xatolik: ma'lumotlarni saqlab bo'lmadi. Keyinroq urinib ko'ring.")
        return

    # ✅ muvaffaqiyatli bo'lsa lock yechamiz
    REG_LOCK.discard(message.from_user.id)

    bot.send_message(message.chat.id, "✅ Ro'yxatdan o'tdingiz!", reply_markup=types.ReplyKeyboardRemove())
    show_main_menu(message.chat.id)


# --- Plan (rooms) ---

@bot.callback_query_handler(func=lambda c: c.data.startswith("plan_"))
@throttle("plan")
def cb_plan(call: types.CallbackQuery) -> None:
    _track_cb(call)
    if not is_registered(call.from_user.id):
        bot.answer_callback_query(call.id, "Avval /start bosing.", show_alert=True)
        return

    chat_id = call.message.chat.id
    data = call.data

    if data == "plan_back_main":
        safe_delete(bot, chat_id, call.message.message_id)
        show_main_menu(chat_id)
        return

    if data in {"plan_2", "plan_3"}:
        safe_delete(bot, chat_id, call.message.message_id)
        rooms = 2 if data.endswith("2") else 3
        caption = PLAN_2_TEXT if rooms == 2 else PLAN_3_TEXT
        send_single_photo(bot, chat_id, plan_image(rooms), caption, reply_markup=back_to_rooms_kb("plan"))
        return

    if data == "plan_back_rooms":
        safe_delete(bot, chat_id, call.message.message_id)
        bot.send_message(chat_id, "Nechi xonali uy qiziq sizga?", reply_markup=choose_rooms_kb("plan"))
        return


# --- Price (rooms) ---

@bot.callback_query_handler(func=lambda c: c.data.startswith("price_"))
@throttle("price")
def cb_price(call: types.CallbackQuery) -> None:
    _track_cb(call)
    if not is_registered(call.from_user.id):
        bot.answer_callback_query(call.id, "Avval /start bosing.", show_alert=True)
        return

    chat_id = call.message.chat.id
    data = call.data

    if data == "price_back_main":
        safe_delete(bot, chat_id, call.message.message_id)
        show_main_menu(chat_id)
        return

    if data in {"price_2", "price_3"}:
        safe_delete(bot, chat_id, call.message.message_id)
        rooms = 2 if data.endswith("2") else 3
        send_single_photo(bot, chat_id, plan_image(rooms), PRICE_TEXT, reply_markup=back_to_rooms_kb("price"))
        return

    if data == "price_back_rooms":
        safe_delete(bot, chat_id, call.message.message_id)
        bot.send_message(chat_id, "Nechi xonali uy bo'yicha narx va to'lov shartlari kerak?", reply_markup=choose_rooms_kb("price"))
        return


# --- Docs ---

@bot.callback_query_handler(func=lambda c: c.data.startswith("docs_"))
@throttle("docs")
def cb_docs(call: types.CallbackQuery) -> None:
    _track_cb(call)
    if not is_registered(call.from_user.id):
        bot.answer_callback_query(call.id, "Avval /start bosing.", show_alert=True)
        return

    chat_id = call.message.chat.id
    data = call.data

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

    if data in category_map:
        safe_delete(bot, chat_id, call.message.message_id)
        path = docs_pdf(category_map[data])
        send_pdf(bot, chat_id, path, reply_markup=back_to_docs_kb())
        return


@bot.callback_query_handler(func=lambda c: c.data == "about_back_main")
@throttle("about")
def cb_about_back(call: types.CallbackQuery) -> None:
    _track_cb(call)
    safe_delete(bot, call.message.chat.id, call.message.message_id)
    show_main_menu(call.message.chat.id)


@bot.callback_query_handler(func=lambda c: c.data.startswith("back_"))
@throttle("back")
def cb_back_generic(call: types.CallbackQuery) -> None:
    """Generic back buttons (e.g., back_process). Returns to main menu."""
    _track_cb(call)
    safe_delete(bot, call.message.chat.id, call.message.message_id)
    show_main_menu(call.message.chat.id)
