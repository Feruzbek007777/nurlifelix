# Nurli Diyor Residence — Telegram Bot

## O'rnatish

```bash
cd nurli_diyor_bot
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Sozlash

Bu botda .env/dotenv yo'q. Sozlamalar `config.py` ichida:
- BOT_TOKEN
- ADMIN_IDS
- CHANNELS

CHANNELS nechta bo'lsa, /start da shuncha "Kanal 1", "Kanal 2" chiqadi.

⚠️ Obuna tekshiruvi faqat public kanal username orqali ishlaydi:
  - https://t.me/kanal_username (yoki @kanal_username)
  - bot kanalda admin bo'lsin

## Kontent
- 7 rasm: assets/images/image1.jpg ... image7.jpg
- Chizma: assets/chizma/2xona.jpg va assets/chizma/3xona.jpg
- PDF: assets/hujjatlar/ses/*.pdf va boshqalar

## Admin
- /admin
- /video (start dagi dumaloq video_note)
- /videos (4 ta video)

## Ishga tushirish
```bash
python main.py
```
