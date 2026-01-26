# -*- coding: utf-8 -*-
"""Bot sozlamalari.

⚠️ Bu botda .env / dotenv YO'Q.
Hamma sozlamani shu fayl ichidan o'zgartirasiz.

Kanal obuna tekshiruv:
- PUBLIC kanal bo'lsa: username orqali ham ishlaydi (ixtiyoriy).
- PRIVATE (maxfiy) kanal bo'lsa: chat_id shart.

✅ Private kanalga kirish uchun URL (invite link) berasiz,
✅ Tekshirish uchun esa chat_id kiritasiz.

Python: 3.13
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


# =====================
# MAJBURIY SOZLAMALAR
# =====================

# @BotFather bergan token
BOT_TOKEN: str = "8487678163:AAHiqPpz-VoXnkyZGEURt_eT27GxQd55Er4"

# Adminlar Telegram IDsi (raqam).
# Masalan: {123456789, 987654321}
ADMIN_IDS: set[int] = {6587587517, 5850984493}


@dataclass(frozen=True)
class ChannelConfig:
    # Tugmada chiqadigan nom: "Kanal 1", "Kanal 2" ...
    name: str
    # Foydalanuvchi bosib kiradigan link (private invite ham bo'ladi)
    url: str
    # PRIVATE kanal uchun: -100... ko'rinishida chat_id (tavsiya: private bo'lsa SHART)
    chat_id: Optional[int] = None
    # PUBLIC kanal bo'lsa: @username yoki "username" (chat_id bo'lmasa shundan tekshiradi)
    username: Optional[str] = None


# Kanal(lar) ro'yxati.
# Nechta bo'lsa, /start da shuncha "📢 Kanal 1", "📢 Kanal 2"... bo'lib chiqadi.
CHANNELS: list[ChannelConfig] = [
    ChannelConfig(
        name="Kanal 1",
        url="https://t.me/+RF_-jh_405I1NDEy",
        chat_id=-1002997873729,   # <-- maxfiy kanal bo'lsa SHUNI qo'yasiz
        username=None,            # public bo'lsa @username ham yozsa bo'ladi (ixtiyoriy)
    ),
]

# "Biz haqimizda" bo'limida chiqadigan rasmiy kanal linki.
OFFICIAL_CHANNEL_URL: str = CHANNELS[0].url if CHANNELS else "https://t.me/"

# =====================
# QOLGAN SOZLAMALAR
# =====================

DB_PATH: str = "database/bot.sqlite3"
TIMEZONE: str = "Asia/Tashkent"
CALLBACK_COOLDOWN_SECONDS: float = 0.8
BROADCAST_SLEEP_SECONDS: float = 0.08
EXCEL_DELAY_SECONDS: int = 5


def _normalize_username(u: Optional[str]) -> Optional[str]:
    if not u:
        return None
    u = u.strip()
    if u.startswith("https://t.me/"):
        u = u.replace("https://t.me/", "")
    if u.startswith("@"):
        u = u[1:]
    return u or None


def validate_config() -> None:
    if not BOT_TOKEN or BOT_TOKEN == "PASTE_YOUR_BOT_TOKEN_HERE":
        raise RuntimeError("BOT_TOKEN qo'yilmagan. config.py ichida BOT_TOKEN ni to'ldiring.")

    if not CHANNELS:
        raise RuntimeError("CHANNELS bo'sh. Kamida 1 ta kanal kiriting.")

    for ch in CHANNELS:
        if not ch.name or not ch.url:
            raise RuntimeError("CHANNELS ichida name/url bo'sh bo'lmasin.")

        # Private bo'lsa chat_id bilan tekshiramiz
        # Public bo'lsa username bo'lmasa ham url dan username chiqarib olish mumkin (ixtiyoriy)
        uname = _normalize_username(ch.username) or _normalize_username(ch.url)

        if ch.chat_id is None and uname is None:
            raise RuntimeError(
                f"'{ch.name}' uchun chat_id ham, username ham topilmadi. "
                "Private bo'lsa chat_id kiriting, public bo'lsa username/link bering."
            )
