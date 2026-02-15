import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./nanobanano.db")
WEBAPP_HOST = os.getenv("WEBAPP_HOST", "0.0.0.0")
WEBAPP_PORT = int(os.getenv("WEBAPP_PORT", "8080"))
FREE_DAILY_LIMIT = int(os.getenv("FREE_DAILY_LIMIT", "3"))
WEBAPP_URL = os.getenv("WEBAPP_URL", "")
GENERATED_DIR = os.getenv("GENERATED_DIR", "generated")

# ── Pricing (Telegram Stars) ──────────────────────────────────
PRICES = {
    "pack_10":  {"stars": 50,  "generations": 10,  "label": "10 генераций — 50 ⭐"},
    "pack_50":  {"stars": 200, "generations": 50,  "label": "50 генераций — 200 ⭐"},
    "pack_100": {"stars": 350, "generations": 100, "label": "100 генераций — 350 ⭐"},
}

PREMIUM_PRICES = {
    "premium_7":  {"stars": 150, "days": 7,  "label": "Premium 7 дней — 150 ⭐"},
    "premium_30": {"stars": 500, "days": 30, "label": "Premium 30 дней — 500 ⭐"},
}
