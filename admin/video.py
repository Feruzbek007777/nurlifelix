# -*- coding: utf-8 -*-
"""Admin video settings.

Commands:
- /video  -> set start video_note
- /videos -> set 4 construction videos (video)

This file registers handlers on import.
"""

from __future__ import annotations

from telebot import types

from bot import bot
from config import ADMIN_IDS
from database.database import set_setting
from keyboards.default import admin_menu


def is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS


# admin_id -> mode
# "await_start_video_note" | "await_construction_videos"
_mode: dict[int, str] = {}

# admin_id -> {"step": int, "file_ids": list[str]}
_wiz: dict[int, dict] = {}


def cancel_video_flow(admin_id: int) -> None:
    _mode.pop(admin_id, None)
    _wiz.pop(admin_id, None)


@bot.message_handler(commands=['video'])
def cmd_video(message: types.Message) -> None:
    if not is_admin(message.from_user.id):
        return
    cancel_video_flow(message.from_user.id)
    _mode[message.from_user.id] = "await_start_video_note"
    bot.send_message(message.chat.id, "Dumaloq videoni yuboring (video_note). Bekor qilish: /cancel")


@bot.message_handler(commands=['videos'])
def cmd_videos(message: types.Message) -> None:
    if not is_admin(message.from_user.id):
        return
    cancel_video_flow(message.from_user.id)
    _mode[message.from_user.id] = "await_construction_videos"
    _wiz[message.from_user.id] = {"step": 1, "file_ids": []}
    bot.send_message(message.chat.id, "1-video ni yuboring (oddiy video). Bekor qilish: /cancel")



@bot.message_handler(commands=['efirvideo'])
def cmd_efirvideo(message: types.Message) -> None:
    if not is_admin(message.from_user.id):
        return
    cancel_video_flow(message.from_user.id)
    _mode[message.from_user.id] = "await_webinar_help_video"
    bot.send_message(message.chat.id, "Webinar uchun video-qo‘llanmani yuboring (oddiy video). Bekor qilish: /cancel")


@bot.message_handler(
    func=lambda m: is_admin(m.from_user.id) and (_mode.get(m.from_user.id) in {"await_start_video_note", "await_construction_videos", "await_webinar_help_video"}),
    content_types=['video_note', 'video', 'text']
)
def video_inputs(message: types.Message) -> None:
    mode = _mode.get(message.from_user.id)
    if not mode:
        return

    # 1) start video_note
    if mode == "await_start_video_note":
        if message.content_type != "video_note":
            bot.send_message(message.chat.id, "Iltimos, dumaloq video yuboring (video_note). Bekor qilish: /cancel")
            return
        set_setting("start_video_note", message.video_note.file_id)  # overwrite
        cancel_video_flow(message.from_user.id)
        bot.send_message(message.chat.id, "✅ Saqlandi! /start bosilganda shu dumaloq video chiqadi.", reply_markup=admin_menu())
        return


    # 1b) webinar help video (oddiy video)
    if mode == "await_webinar_help_video":
        if message.content_type != "video":
            bot.send_message(message.chat.id, "Iltimos, oddiy video yuboring (video). Bekor qilish: /cancel")
            return
        set_setting("webinar_help_video", message.video.file_id)  # overwrite
        cancel_video_flow(message.from_user.id)
        bot.send_message(message.chat.id, "✅ Saqlandi! Webinar boshlanganda shu video qo‘llanma yuboriladi.", reply_markup=admin_menu())
        return

    # 2) 4 videos wizard
    if mode == "await_construction_videos":
        wiz = _wiz.get(message.from_user.id)
        if not wiz:
            cancel_video_flow(message.from_user.id)
            bot.send_message(message.chat.id, "Wizard topilmadi. /videos ni qayta bosing.", reply_markup=admin_menu())
            return

        if message.content_type != "video":
            bot.send_message(message.chat.id, "Iltimos, oddiy video yuboring (video). Bekor qilish: /cancel")
            return

        wiz["file_ids"].append(message.video.file_id)
        step = int(wiz.get("step", 1))

        if step < 4:
            wiz["step"] = step + 1
            bot.send_message(message.chat.id, f"{step+1}-video ni yuboring (video):")
            return

        ids = wiz["file_ids"]
        if len(ids) >= 4:
            # overwrite
            set_setting("construction_video_1", ids[0])
            set_setting("construction_video_2", ids[1])
            set_setting("construction_video_3", ids[2])
            set_setting("construction_video_4", ids[3])

        cancel_video_flow(message.from_user.id)
        bot.send_message(message.chat.id, "✅ Saqlandi! Qurilish bo'limida 4 ta video birga ketadi.", reply_markup=admin_menu())
        return
