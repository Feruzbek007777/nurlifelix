# -*- coding: utf-8 -*-
"""Admin text handlers.

Admin enters with /admin.
Broadcast is started from "📣 Xabar yuborish" button.
"""

from __future__ import annotations

import time
from pathlib import Path

from telebot import types

from bot import bot
from config import ADMIN_IDS, EXCEL_DELAY_SECONDS
from database.database import iter_active_users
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

# ✅ video handlerlarni alohida faylga o'tkazdik (import qilinsa handlerlar ro'yxatdan o'tadi)
from admin import video as _admin_video  # noqa: F401
from admin.video import cancel_video_flow


_admin_mode: dict[int, str] = {}  # admin_id -> mode ("broadcast")


def is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS


@bot.message_handler(commands=['admin'])
def cmd_admin(message: types.Message) -> None:
    if not is_admin(message.from_user.id):
        bot.send_message(message.chat.id, "Bu buyruq faqat admin uchun.")
        return
    bot.send_message(message.chat.id, "Admin panel ✅", reply_markup=admin_menu())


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
    cancel_video_flow(message.from_user.id)  # ✅ video wizard ham to'xtaydi
    bot.send_message(message.chat.id, "Bekor qilindi.", reply_markup=admin_menu())


@bot.message_handler(func=lambda m: is_admin(m.from_user.id), content_types=['video_note', 'video', 'text', 'photo', 'document', 'audio', 'voice', 'sticker'])
def admin_inputs(message: types.Message) -> None:
    mode = _admin_mode.get(message.from_user.id)
    if mode != "broadcast":
        return

    user_ids = list(iter_active_users())
    bot.send_message(message.chat.id, f"Tarqatish boshlandi. Userlar: {len(user_ids)}")

    res = broadcast_copy_message(bot, from_chat_id=message.chat.id, message_id=message.message_id, user_ids=user_ids)
    _admin_mode.pop(message.from_user.id, None)

    bot.send_message(
        message.chat.id,
        f"✅ Yakunlandi\n\nYuborildi: {res['sent']}\nBloklaganlar: {res['blocked']}\nXatolik: {res['failed']}",
        reply_markup=admin_menu(),
    )
