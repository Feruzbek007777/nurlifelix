# -*- coding: utf-8 -*-
"""User text handlers (messages).

Only "messages" are handled here.
Inline button callbacks are in user/callbacks.py
"""

from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

from telebot import types

from bot import bot
from config import CHANNELS, OFFICIAL_CHANNEL_URL, TIMEZONE
from database.database import upsert_user, is_registered, get_setting
from keyboards.default import (
    user_main_menu,
    request_phone_kb,
    BTN_PROJECT,
    BTN_PLAN,
    BTN_PRICE,
    BTN_DOCS,
    BTN_PROCESS,
    BTN_ABOUT,
)
from keyboards.inline import subscription_kb, choose_rooms_kb, docs_menu_kb, back_to_main_kb

from user.helper import (
    PROJECT_TEXT,
    ABOUT_CONTACT,
    ABOUT_MAPS_URL,
    CONSTRUCTION_CAPTION,
    project_images,
    send_images_album,
    send_construction_videos_from_file_ids,
    check_subscriptions,
    is_valid_name,
    normalize_phone,
)
from database.database import set_registration


# ✅ Loop bo'lmasligi uchun lock (registratsiya jarayonida)
REG_LOCK: set[int] = set()


def _now_iso() -> str:
    return datetime.now(ZoneInfo(TIMEZONE)).strftime("%Y-%m-%d %H:%M:%S")


def _track_user(message: types.Message) -> None:
    try:
        upsert_user(message.from_user.id, getattr(message.from_user, "username", None), _now_iso())
    except Exception:
        pass


# --- Registration flow (start va callbacks ikkalasi ham shu yerdan ishlatadi) ---

def ask_name(chat_id: int) -> types.Message:
    return bot.send_message(chat_id, "Ismingizni kiriting (kamida 4 ta harf):")


def ask_phone(chat_id: int) -> types.Message:
    # ✅ ORTGA YO'Q (sen aytgandek)
    return bot.send_message(
        chat_id,
        "Telefon raqamingizni yuboring:\n"
        "Namuna: +998901234567\n"
        "yoki *📱 Raqamni ulashish* tugmasini bosing.",
        parse_mode="Markdown",
        reply_markup=request_phone_kb(),
    )


def show_main_menu(chat_id: int) -> None:
    bot.send_message(chat_id, "Asosiy menyu ✅", reply_markup=user_main_menu())


def start_registration(chat_id: int, user_id: int) -> None:
    """Registratsiyani bitta marta boshlaydi (loop bo'lmasin)."""
    if user_id in REG_LOCK:
        bot.send_message(chat_id, "📝 Ro'yxatdan o'tish jarayoni davom etyapti. Iltimos, ismingizni kiriting.")
        return
    REG_LOCK.add(user_id)
    msg = ask_name(chat_id)
    bot.register_next_step_handler(msg, _step_name)


def _step_name(message: types.Message) -> None:
    txt = (message.text or "").strip()

    # Komanda yozilsa jarayonni to'xtatamiz
    if txt.startswith("/"):
        REG_LOCK.discard(message.from_user.id)

        cmd = txt.split()[0].lower()
        if cmd == "/start":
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

    # Komanda yozilsa jarayonni to'xtatamiz
    if txt.startswith("/"):
        REG_LOCK.discard(message.from_user.id)

        cmd = txt.split()[0].lower()
        if cmd == "/start":
            cmd_start(message)
            return
        if cmd == "/admin":
            from admin.text_handlers import cmd_admin
            cmd_admin(message)
            return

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

    try:
        set_registration(message.from_user.id, full_name, phone, _now_iso())
    except Exception:
        REG_LOCK.discard(message.from_user.id)
        bot.send_message(message.chat.id, "Xatolik: ma'lumotlarni saqlab bo'lmadi. Keyinroq urinib ko'ring.")
        return

    REG_LOCK.discard(message.from_user.id)
    bot.send_message(message.chat.id, "✅ Ro'yxatdan o'tdingiz!", reply_markup=types.ReplyKeyboardRemove())
    show_main_menu(message.chat.id)


# --- /start ---

@bot.message_handler(commands=["start"])
def cmd_start(message: types.Message) -> None:
    _track_user(message)

    # /start bosilganda avvalgi jarayon bo'lsa ham qayta toza boshlansin
    REG_LOCK.discard(message.from_user.id)

    # Start video_note (agar admin o'rnatgan bo'lsa)
    start_vn = get_setting("start_video_note")
    if start_vn:
        try:
            bot.send_video_note(message.chat.id, start_vn)
        except Exception:
            pass

    # ✅ Agar obuna bo'lgan bo'lsa — tasdiqlashni KUTMAYDI
    ok, _err = check_subscriptions(bot, message.from_user.id)
    if ok:
        if is_registered(message.from_user.id):
            show_main_menu(message.chat.id)
        else:
            start_registration(message.chat.id, message.from_user.id)
        return

    # Obuna bo'lmagan bo'lsa — kanal ro'yxatini chiqaramiz
    text = "Botni ishlatish uchun quyidagi kanal(lar)ga obuna bo'ling, so'ng \"✅ Tasdiqlash\" ni bosing."
    bot.send_message(message.chat.id, text, reply_markup=subscription_kb(CHANNELS))


# --- Main menu buttons ---

@bot.message_handler(func=lambda m: bool(m.text) and m.text in {BTN_PROJECT, BTN_PLAN, BTN_PRICE, BTN_DOCS, BTN_PROCESS, BTN_ABOUT})
def handle_main_menu(message: types.Message) -> None:
    _track_user(message)

    if not is_registered(message.from_user.id):
        bot.send_message(message.chat.id, "Avval ro'yxatdan o'ting. /start bosing.")
        return

    if message.text == BTN_PROJECT:
        imgs = project_images()
        send_images_album(bot, message.chat.id, imgs, caption_text="")
        bot.send_message(message.chat.id, PROJECT_TEXT)
        return

    if message.text == BTN_PLAN:
        bot.send_message(message.chat.id, "Nechi xonali uy qiziq sizga?", reply_markup=choose_rooms_kb("plan"))
        return

    if message.text == BTN_PRICE:
        bot.send_message(message.chat.id, "Nechi xonali uy bo'yicha narx va to'lov shartlari kerak?", reply_markup=choose_rooms_kb("price"))
        return

    if message.text == BTN_DOCS:
        bot.send_message(message.chat.id, "Qaysi hujjat kerak?", reply_markup=docs_menu_kb())
        return

    if message.text == BTN_PROCESS:
        ids = [
            get_setting("construction_video_1"),
            get_setting("construction_video_2"),
            get_setting("construction_video_3"),
            get_setting("construction_video_4"),
        ]
        file_ids = [x for x in ids if x]

        if len(file_ids) == 4:
            ok = send_construction_videos_from_file_ids(bot, message.chat.id, file_ids)
            if not ok:
                bot.send_message(message.chat.id, "Videolarni yuborishda xatolik. /videos orqali qayta saqlang.")
        else:
            bot.send_message(message.chat.id, "Hozircha videolar sozlanmagan. Admin /videos orqali 4 ta video kiritsin.")

        bot.send_message(message.chat.id, CONSTRUCTION_CAPTION, reply_markup=back_to_main_kb("process"))
        return

    if message.text == BTN_ABOUT:
        from keyboards.inline import about_kb
        bot.send_message(
            message.chat.id,
            "Biz haqimizda / Aloqa:",
            reply_markup=about_kb(OFFICIAL_CHANNEL_URL, ABOUT_MAPS_URL, ABOUT_CONTACT),
        )
        return
