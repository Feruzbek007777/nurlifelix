# -*- coding: utf-8 -*-
"""Admin text handlers.

Admin enters with /admin.
Also supports:
- /video  -> set start video_note
- /videos -> set 4 construction videos

Broadcast is started from "📣 Xabar yuborish" button.
"""

from __future__ import annotations

import time
from pathlib import Path

from telebot import types

from bot import bot
from config import ADMIN_IDS, EXCEL_DELAY_SECONDS
from database.database import iter_active_users, set_setting
from keyboards.default import (
    admin_menu,
    user_main_menu,
    BTN_ADMIN_CLIENTS,
    BTN_ADMIN_STATS,
    BTN_ADMIN_BROADCAST,
    BTN_ADMIN_MAIN,
)
from utils.safe_telegram import broadcast_copy_message
from admin.helper import build_clients_excel, stats_text


# --- admin runtime state (in memory) ---
_admin_mode: dict[int, str] = {}  # admin_id -> mode
_video_wizard: dict[int, dict] = {}  # {step:int, file_ids:list}


def is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS


@bot.message_handler(commands=['admin'])
def cmd_admin(message: types.Message) -> None:
    if not is_admin(message.from_user.id):
        bot.send_message(message.chat.id, "Bu buyruq faqat admin uchun.")
        return
    bot.send_message(message.chat.id, "Admin panel ✅", reply_markup=admin_menu())


@bot.message_handler(commands=['video'])
def cmd_video(message: types.Message) -> None:
    if not is_admin(message.from_user.id):
        return
    _admin_mode[message.from_user.id] = "await_start_video_note"
    bot.send_message(message.chat.id, "Dumaloq videoni (video_note) kiriting:")


@bot.message_handler(commands=['videos'])
def cmd_videos(message: types.Message) -> None:
    if not is_admin(message.from_user.id):
        return
    _video_wizard[message.from_user.id] = {"step": 1, "file_ids": []}
    _admin_mode[message.from_user.id] = "await_construction_videos"
    bot.send_message(message.chat.id, "1-video ni kiriting (video):")


@bot.message_handler(func=lambda m: is_admin(m.from_user.id) and bool(m.text) and m.text in {BTN_ADMIN_CLIENTS, BTN_ADMIN_STATS, BTN_ADMIN_BROADCAST, BTN_ADMIN_MAIN})
def admin_menu_actions(message: types.Message) -> None:
    if message.text == BTN_ADMIN_CLIENTS:
        bot.send_message(message.chat.id, "Excel fayl yuborilmoqda...")
        time.sleep(EXCEL_DELAY_SECONDS)
        out = Path("logs") / "clients.xlsx"
        build_clients_excel(out)
        with open(out, "rb") as f:
            bot.send_document(message.chat.id, f, caption="Mijozlar ro'yxati")
        return

    if message.text == BTN_ADMIN_STATS:
        bot.send_message(message.chat.id, stats_text(), parse_mode="Markdown")
        return

    if message.text == BTN_ADMIN_BROADCAST:
        _admin_mode[message.from_user.id] = "broadcast"
        bot.send_message(message.chat.id, "Xabarni yuboring (text/photo/video/pdf va h.k.).\nBekor qilish uchun /cancel")
        return

    if message.text == BTN_ADMIN_MAIN:
        bot.send_message(message.chat.id, "Asosiy menyu ✅", reply_markup=user_main_menu())
        return


@bot.message_handler(commands=['cancel'])
def cmd_cancel(message: types.Message) -> None:
    if not is_admin(message.from_user.id):
        return
    _admin_mode.pop(message.from_user.id, None)
    _video_wizard.pop(message.from_user.id, None)
    bot.send_message(message.chat.id, "Bekor qilindi.", reply_markup=admin_menu())


# --- Admin content inputs ---

@bot.message_handler(func=lambda m: is_admin(m.from_user.id), content_types=['video_note', 'video', 'text', 'photo', 'document', 'audio', 'voice', 'sticker'])
def admin_inputs(message: types.Message) -> None:
    mode = _admin_mode.get(message.from_user.id)
    if not mode:
        return

    # 1) start video_note
    if mode == "await_start_video_note":
        if message.content_type != "video_note":
            bot.send_message(message.chat.id, "Iltimos, dumaloq video yuboring (video_note). /cancel")
            return
        file_id = message.video_note.file_id
        set_setting("start_video_note", file_id)
        _admin_mode.pop(message.from_user.id, None)
        bot.send_message(message.chat.id, "✅ Saqlandi! Endi /start bosilganda shu video chiqadi.", reply_markup=admin_menu())
        return

    # 2) construction videos wizard (4 videos)
    if mode == "await_construction_videos":
        wiz = _video_wizard.get(message.from_user.id)
        if not wiz:
            bot.send_message(message.chat.id, "Wizard topilmadi. /videos ni qayta bosing.")
            _admin_mode.pop(message.from_user.id, None)
            return

        if message.content_type != "video":
            bot.send_message(message.chat.id, "Iltimos, video yuboring (video). /cancel")
            return

        wiz["file_ids"].append(message.video.file_id)
        step = int(wiz.get("step", 1))

        if step < 4:
            wiz["step"] = step + 1
            bot.send_message(message.chat.id, f"{step+1}-video ni kiriting (video):")
            return

        # done
        ids = wiz["file_ids"]
        if len(ids) == 4:
            set_setting("construction_video_1", ids[0])
            set_setting("construction_video_2", ids[1])
            set_setting("construction_video_3", ids[2])
            set_setting("construction_video_4", ids[3])

        _admin_mode.pop(message.from_user.id, None)
        _video_wizard.pop(message.from_user.id, None)
        bot.send_message(message.chat.id, "✅ Saqlandi! Qurilish jarayoni bo'limida 4 ta video bittada ketadi.", reply_markup=admin_menu())
        return

    # 3) broadcast
    if mode == "broadcast":
        # copy this message to all active users (not blocked)
        user_ids = list(iter_active_users())
        bot.send_message(message.chat.id, f"Tarqatish boshlandi. Userlar: {len(user_ids)}")

        res = broadcast_copy_message(bot, from_chat_id=message.chat.id, message_id=message.message_id, user_ids=user_ids)
        _admin_mode.pop(message.from_user.id, None)
        bot.send_message(
            message.chat.id,
            f"✅ Yakunlandi\n\nYuborildi: {res['sent']}\nBloklaganlar: {res['blocked']}\nXatolik: {res['failed']}",
            reply_markup=admin_menu(),
        )
        return
