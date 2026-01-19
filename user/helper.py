# -*- coding: utf-8 -*-
"""User-side helper functions: validation, subscription check, content sending."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Iterable

from telebot import TeleBot, types

from config import CHANNELS


PROJECT_TEXT = (
    "✨ Har kunni tabiat bilan uyg‘un yashang\n"
    "✨ Bolalar va kattalar uchun ochiq sport hududi\n"
    "✨ Kundalik qulaylik: yaqin va xavfsiz avtoturargoh\n"
    "✨ Zamonaviy, osoyishta va qulay muhit"
)

PLAN_2_TEXT = (
    "2 xonali — **karobka holati**:\n"
    "• Kirish eshigi va tashqi oynalar o‘rnatiladi\n"
    "• Qora suvoq holatida topshiriladi\n\n"
    "2 xonali — **remont holati**:\n"
    "• Siz faqat yotoqxona mebelini olib kelasiz\n"
    "• Qolgan barcha ishlar tayyor bo‘ladi: gaz, suv, elektr, santexnika, pol qoplamalari"
)

PLAN_3_TEXT = (
    "3 xonali — **karobka holati**:\n"
    "• Kirish eshigi va tashqi oynalar o‘rnatiladi\n"
    "• Qora suvoq holatida topshiriladi\n\n"
    "3 xonali — **remont holati**:\n"
    "• Siz faqat yotoqxona mebelini olib kelasiz\n"
    "• Qolgan barcha ishlar tayyor bo‘ladi: gaz, suv, elektr, santexnika, pol qoplamalari"
)

PRICE_TEXT = ("💳 To‘lov shartlari: \n"
"• 💯 100% to‘lov qilgan mijozlarimizga — 🎉 25% chegirma, 🎁 qo‘shimcha maxsus sovg‘alar. \n"
"• 💸 50% oldindan to‘lov qilgan mijozlarimizga — ✨ 10% chegirma, 🎊 maxsus bonuslar. \n"

"📆 Bo‘lib to‘lash shartlari: \n"
"• ⏳ 48 oyga bo‘lib to‘lash imkoniyati mavjud. \n"
"• ❌ Penya va foizlarsiz. \n"

"💰 Boshlang‘ich to‘lov: \n"
"• 🔑 Atigi 20% boshlang‘ich to‘lov bilan uy xarid qilish mumkin. \n"

"🏡 Qo‘shimcha imkoniyatlar: \n"
"• ⭐️ Barcha uylarimiz ushbu qulay shartlar asosida taklif etiladi. \n"
)

CONSTRUCTION_CAPTION = (
    "Нурли Диёр лойихасининг қурилиш жараёнларини сахифамизда кузатиб боринг !\n\n"
    "📞Мурожаат учун :\n"
    "+998772758677\n\n"
    "🏠𝐍𝐮𝐫𝐥𝐢 𝐃𝐢𝐲𝐨𝐫 𝐑𝐞𝐬𝐢𝐝𝐞𝐧𝐜𝐞 - сизнинг орзуингиздаги уйлар"
)

ABOUT_CONTACT = "@allfabro"
ABOUT_MAPS_URL = "https://maps.app.goo.gl/UhxsmACBMC2TE7xCA?g_st=atm"


# --- Validation ---

_NAME_RE = re.compile(r"^[A-Za-zА-Яа-яЁёЎўҚқҒғҲҳʼ'\s-]{4,}$")
_PHONE_RE = re.compile(r"^\+?998\d{9}$")


def is_valid_name(name: str) -> bool:
    name = (name or "").strip()
    return bool(_NAME_RE.match(name))


def normalize_phone(raw: str) -> str | None:
    s = (raw or "").strip().replace(" ", "").replace("-", "").replace("(", "").replace(")", "")
    if s.startswith("998") and not s.startswith("+"):
        s = "+" + s
    if _PHONE_RE.match(s):
        if not s.startswith("+"):
            s = "+" + s
        return s
    return None


# --- Kanalga obuna tekshiruvi ---

def check_subscriptions(bot, user_id: int):
    for ch in CHANNELS:
        chat_id = None

        if getattr(ch, "chat_id", None):
            chat_id = ch.chat_id
            if isinstance(chat_id, int) and chat_id > 0:
                chat_id = -chat_id

        if chat_id is None and getattr(ch, "username", None):
            uname = str(ch.username).strip()
            if uname and not uname.startswith("@"):
                uname = "@" + uname
            if uname:
                chat_id = uname

        if chat_id is None:
            return False, f"'{ch.name}' kanali uchun chat_id/username topilmadi."

        try:
            member = bot.get_chat_member(chat_id, user_id)
            if member.status in ("left", "kicked"):
                return False, f"❌ {ch.name} kanaliga obuna bo'ling."
        except Exception:
            return False, f"❌ {ch.name} kanalini tekshirib bo'lmadi. Botni kanalda admin qiling."

    return True, None


# --- Assets ---

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"


def _first_file(folder: Path, exts: tuple[str, ...]) -> Path | None:
    if not folder.exists():
        return None
    for p in sorted(folder.iterdir()):
        if p.is_file() and p.suffix.lower() in exts and p.name != ".gitkeep":
            return p
    return None


def _find_folder_case_insensitive(parent: Path, name_lower: str) -> Path | None:
    if not parent.exists():
        return None
    for d in parent.iterdir():
        if d.is_dir() and d.name.strip().lower() == name_lower:
            return d
    return None


def project_images() -> list[Path]:
    folder = ASSETS_DIR / "images"
    paths: list[Path] = []
    for i in range(1, 8):
        for ext in (".jpg", ".jpeg", ".png", ".webp"):
            p = folder / f"image{i}{ext}"
            if p.exists():
                paths.append(p)
                break

    if len(paths) < 7 and folder.exists():
        extras = [
            p for p in sorted(folder.iterdir())
            if p.is_file()
            and p.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp")
            and p.name != ".gitkeep"
        ]
        for p in extras:
            if p not in paths:
                paths.append(p)
            if len(paths) >= 7:
                break

    return paths[:7]


def plan_image(rooms: int) -> Path | None:
    folder = ASSETS_DIR / "chizma"
    stem = "2xona" if rooms == 2 else "3xona"
    for ext in (".jpg", ".jpeg", ".png", ".webp"):
        p = folder / f"{stem}{ext}"
        if p.exists():
            return p
    return _first_file(folder, (".jpg", ".jpeg", ".png", ".webp"))


def docs_pdf(category: str) -> Path | None:
    base = ASSETS_DIR / "hujjatlar"
    cat = (category or "").strip().lower()
    if not cat:
        return None

    folder = base / cat
    if folder.exists():
        p = _first_file(folder, (".pdf",))
        if p:
            return p

    alt = _find_folder_case_insensitive(base, cat)
    if alt:
        p = _first_file(alt, (".pdf",))
        if p:
            return p

    return None


# --- Sending helpers ---

def send_album_photos(bot: TeleBot, chat_id: int, paths: Iterable[Path], caption_text: str = "") -> bool:
    """Try media_group; if fails, fallback to at least first photo."""
    paths = [p for p in list(paths) if p and p.exists()]
    if not paths:
        bot.send_message(chat_id, "Hozircha rasmlar yuklanmagan.")
        return False

    files = []
    try:
        medias: list[types.InputMediaPhoto] = []
        for idx, p in enumerate(paths):
            f = open(p, "rb")
            files.append(f)
            inp = types.InputFile(f)
            m = types.InputMediaPhoto(inp)
            if idx == 0 and caption_text:
                m.caption = caption_text
            medias.append(m)

        bot.send_media_group(chat_id, medias)
        return True

    except Exception:
        # ✅ fallback: hech bo'lmasa 1-rasm chiqsin
        try:
            with open(paths[0], "rb") as f0:
                bot.send_photo(chat_id, f0, caption=caption_text or None)
            for p in paths[1:]:
                with open(p, "rb") as fx:
                    bot.send_photo(chat_id, fx)
            return True
        except Exception:
            bot.send_message(chat_id, "Rasmlarni yuborishda xatolik. (assets/images) ni tekshiring.")
            return False

    finally:
        for f in files:
            try:
                f.close()
            except Exception:
                pass



def send_images_album(bot, chat_id: int, paths: Iterable[Path], caption_text: str = "") -> bool:
    """
    2..10 ta rasmni BIRTA ALBOM (media_group) qilib yuboradi.
    caption faqat 1-rasmga qo'yiladi (Telegram shunaqa).
    """
    paths = [p for p in list(paths) if p and Path(p).exists()]
    if not paths:
        bot.send_message(chat_id, "Hozircha rasmlar yuklanmagan. (assets/images) ni tekshiring.")
        return False

    media: list[types.InputMediaPhoto] = []
    opened_files = []
    try:
        for i, p in enumerate(paths[:10]):  # Telegram limit: 10 ta
            f = open(p, "rb")
            opened_files.append(f)
            if i == 0 and caption_text:
                media.append(types.InputMediaPhoto(f, caption=caption_text))
            else:
                media.append(types.InputMediaPhoto(f))
        bot.send_media_group(chat_id, media)
        return True
    except Exception as e:
        bot.send_message(chat_id, f"Rasmlarni albom qilib yuborishda xatolik: {e}")
        return False
    finally:
        for f in opened_files:
            try:
                f.close()
            except Exception:
                pass


def send_single_photo(bot: TeleBot, chat_id: int, path: Path | None, caption: str, reply_markup=None) -> None:
    if path is None or not path.exists():
        bot.send_message(chat_id, "Hozircha rasm yuklanmagan. (assets/chizma) ni tekshiring.", reply_markup=reply_markup)
        return
    try:
        with open(path, "rb") as f:
            bot.send_photo(chat_id, f, caption=caption, parse_mode="Markdown", reply_markup=reply_markup)
    except Exception:
        bot.send_message(chat_id, "Rasm yuborishda xatolik.", reply_markup=reply_markup)


def send_pdf(bot: TeleBot, chat_id: int, path: Path | None, caption: str = "", reply_markup=None) -> None:
    if path is None or not path.exists():
        bot.send_message(chat_id, "Hozircha PDF yuklanmagan. (assets/hujjatlar) ni tekshiring.", reply_markup=reply_markup)
        return
    try:
        with open(path, "rb") as f:
            bot.send_document(chat_id, f, caption=caption, reply_markup=reply_markup)
    except Exception:
        bot.send_message(chat_id, "PDF yuborishda xatolik.", reply_markup=reply_markup)


def send_construction_videos_from_file_ids(bot: TeleBot, chat_id: int, file_ids: list[str]) -> bool:
    try:
        medias = [types.InputMediaVideo(fid) for fid in file_ids]
        bot.send_media_group(chat_id, medias)
        return True
    except Exception:
        return False
