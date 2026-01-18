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

# ✅ MUHIM: helper.py yangilangandan keyin shu importlar mos bo'ladi
from user.helper import (
    PROJECT_TEXT,
    ABOUT_CONTACT,
    ABOUT_MAPS_URL,
    CONSTRUCTION_CAPTION,
    project_images,
    send_album_photos,
# ✅ oldingi send_album_photos o'rniga
    send_construction_videos_from_file_ids,
)


def _now_iso() -> str:
    return datetime.now(ZoneInfo(TIMEZONE)).strftime("%Y-%m-%d %H:%M:%S")


def _track_user(message: types.Message) -> None:
    try:
        upsert_user(message.from_user.id, getattr(message.from_user, "username", None), _now_iso())
    except Exception:
        # never break bot because of DB issues
        pass


@bot.message_handler(commands=["start"])
def cmd_start(message: types.Message) -> None:
    _track_user(message)

    # Send start video_note if admin set it
    start_vn = get_setting("start_video_note")
    if start_vn:
        try:
            bot.send_video_note(message.chat.id, start_vn)
        except Exception:
            # ignore if file_id invalid
            pass

    text = "Botni ishlatish uchun quyidagi kanal(lar)ga obuna bo'ling, so'ng \"✅ Tasdiqlash\" ni bosing."
    bot.send_message(message.chat.id, text, reply_markup=subscription_kb(CHANNELS))


# --- Registration flow via next_step_handler (called from callbacks) ---

def ask_name(chat_id: int) -> types.Message:
    return bot.send_message(chat_id, "Ismingizni kiriting (kamida 4 ta harf):")


def ask_phone(chat_id: int) -> types.Message:
    # ✅ Sen aytgandek: request_phone keyboardda ORTGA YO'Q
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


# --- Main menu buttons ---

@bot.message_handler(func=lambda m: bool(m.text) and m.text in {BTN_PROJECT, BTN_PLAN, BTN_PRICE, BTN_DOCS, BTN_PROCESS, BTN_ABOUT})
def handle_main_menu(message: types.Message) -> None:
    _track_user(message)

    if not is_registered(message.from_user.id):
        bot.send_message(message.chat.id, "Avval ro'yxatdan o'ting. /start bosing.")
        return

    if message.text == BTN_PROJECT:
        # ✅ 7 images album + text
        # helper.py endi .png/.jpg farq qilmasdan topadi (image1.png ... image7.png)
        imgs = project_images()
        # Albom yuboriladi (topilmasa bot yiqilmaydi, faqat "Rasmlar topilmadi" deb yuboradi)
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
        # Prefer file_ids set by admin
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

        # caption + back button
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
