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
from database.database import upsert_user, is_registered, get_setting, ensure_webinar_row, get_webinar_state
from keyboards.default import (
    user_main_menu,
    request_phone_kb,
    BTN_DOCS,
    BTN_ABOUT,
)
from keyboards.inline import subscription_kb, choose_rooms_kb, docs_menu_kb, back_to_main_kb, webinar_time_kb, webinar_ready_kb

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



# --- Webinar flow texts ---
WEBINAR_INTRO_CAPTION = (
    "✨ Assalomu alaykum!\n\n"
    "😊 Guliston shahrida shu paytgacha bo‘lmagan katta aksiya kanaliga xush kelibsiz!\n\n"
    "✨ Men Nuriddin Yusupov 10 yildan buyon qurilish sohasidaman, “Nurli Diyor” qurilish kompaniyasi asoschisiman.\n\n"
    "❗️ Endi esa siz, Sirdaryoliklar uchun ulkan imkoniyat taqdim etamiz!\n\n"
    "Efirdа qatnashish uchun Sizga qaysi vaqt qulay?\n"
    "Videoni ko‘rib bo‘lgach, shu xabar ostidan o‘zingizga QULAY VAQTNI tanlang👇"
)

WEBINAR_BOOKING_TEMPLATE = (
    "📌 Ertaga {time} da boshlanadigan Efirda bepul qatnashish uchun joy band qildingiz!\n\n"
    "⚠️ Bu imkoniyat qayta bo‘lmasligi mumkin, shuning uchun telefoningizga hoziroq eslatma (budilnik) qo‘ying!\n\n"
    "Endi esa kiritgan ma’lumotlaringizdan foydalanib, Siz uchun Ozish rejasini tuzamiz.\n\n"
    "Tayyormisiz? Bildiring👇"
)

WEBINAR_STEP1_TEXT = (
    "1-QADAM: Webinar’da qatnashishga tayyormisiz?\n\n"
    "Bu webinar — siz uchun katta imkoniyatlar eshigi.\n"
    "Unda siz:\n"
    "🏗 eng foydali takliflar\n"
    "💰 katta chegirmalar\n"
    "📊 real variantlar\n"
    "📌 va maxsus aksiyalar haqida bilib olasiz.\n\n"
    "Ishtirok etishga tayyor bo‘lsangiz, davom etish uchun tugmani bosing 👇"
)

WEBINAR_FINAL_TEXT = (
    "🎉 Ajoyib!\n"
    "Ertaga webinarda ko‘rishguncha. Webinar oldidan sizga xabar yuboramiz ogohlantirish uchun.\n"
    "Botda aktiv bo'ling!"
)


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

def _start_image_path():
    # Prefer assets/images/start.png if exists, else fallback to first project image.
    from pathlib import Path
    from user.helper import ASSETS_DIR, project_images
    p = ASSETS_DIR / "images" / "start.png"
    if p.exists():
        return p
    imgs = project_images()
    return imgs[0] if imgs else None


def show_webinar_time_choice(chat_id: int) -> None:
    """Send intro photo+caption with 20:00/21:00 inline buttons."""
    path = _start_image_path()
    if path and path.exists():
        try:
            with open(path, "rb") as f:
                bot.send_photo(chat_id, f, caption=WEBINAR_INTRO_CAPTION, reply_markup=webinar_time_kb())
                return
        except Exception:
            pass
    bot.send_message(chat_id, WEBINAR_INTRO_CAPTION, reply_markup=webinar_time_kb())


def show_webinar_booking(chat_id: int, time_str: str) -> None:
    bot.send_message(chat_id, WEBINAR_BOOKING_TEMPLATE.format(time=time_str), reply_markup=webinar_ready_kb(1))


def show_webinar_step1(chat_id: int) -> None:
    bot.send_message(chat_id, WEBINAR_STEP1_TEXT, reply_markup=webinar_ready_kb(2))


def show_webinar_final(chat_id: int) -> None:
    bot.send_message(chat_id, WEBINAR_FINAL_TEXT, reply_markup=user_main_menu())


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
    # Webinar flow starts here
    try:
        ensure_webinar_row(message.from_user.id, _now_iso())
    except Exception:
        pass
    show_webinar_time_choice(message.chat.id)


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
        uid = message.from_user.id
        if is_registered(uid):
            # Ensure webinar row and continue appropriate step
            try:
                ensure_webinar_row(uid, _now_iso())
                st = get_webinar_state(uid) or {}
            except Exception:
                st = {}
            chosen = (st.get("chosen_time") or "").strip()
            step = int(st.get("onboarding_step") or 0)
            if not chosen:
                show_webinar_time_choice(message.chat.id)
            else:
                # Step 1: booking ready
                if step < 2:
                    show_webinar_booking(message.chat.id, chosen)
                elif step < 3:
                    show_webinar_step1(message.chat.id)
                else:
                    show_main_menu(message.chat.id)
        else:
            start_registration(message.chat.id, uid)
        return

    # Obuna bo'lmagan bo'lsa — kanal ro'yxatini chiqaramiz
    text = "Botni ishlatish uchun quyidagi kanal(lar)ga obuna bo'ling, so'ng \"✅ Tasdiqlash\" ni bosing."
    bot.send_message(message.chat.id, text, reply_markup=subscription_kb(CHANNELS))


# --- Main menu buttons ---

@bot.message_handler(func=lambda m: bool(m.text) and m.text in {BTN_DOCS, BTN_ABOUT})
def handle_main_menu(message: types.Message) -> None:
    _track_user(message)

    if not is_registered(message.from_user.id):
        bot.send_message(message.chat.id, "Avval ro'yxatdan o'ting. /start bosing.")
        return

    if message.text == BTN_DOCS:
        bot.send_message(message.chat.id, "Qaysi hujjat kerak?", reply_markup=docs_menu_kb())
        return

    if message.text == BTN_ABOUT:
        from keyboards.inline import about_kb
        bot.send_message(
            message.chat.id,
            "Biz haqimizda / Aloqa:",
            reply_markup=about_kb(OFFICIAL_CHANNEL_URL, ABOUT_MAPS_URL, ABOUT_CONTACT),
        )
        return
