"""App-wide settings.

Every value can be overridden with an environment variable, so the same code
runs on a laptop, in the tests (which point DATABASE_URL at a temp file) and on
a server.
"""
import os
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent          # .../cse471_bagan_bilash/app
PROJECT_DIR = APP_DIR.parent                       # .../cse471_bagan_bilash

# One SQLite file for the whole app (the old code had five separate ones).
DATABASE_URL = os.getenv(
    "DATABASE_URL", f"sqlite:///{(PROJECT_DIR / 'bagan_bilash.db').as_posix()}"
)

# Signs the login cookie. Change it anywhere other than your own laptop.
SECRET_KEY = os.getenv("SECRET_KEY", "dev-only-secret-change-me")

# Uploaded pictures (profile photos, swap photos, listing photos).
UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", APP_DIR / "static" / "uploads"))
MAX_UPLOAD_BYTES = 2 * 1024 * 1024  # 2 MB
ALLOWED_IMAGE_TYPES = {".jpg", ".jpeg", ".png", ".webp", ".gif"}

# How long the simulated courier takes to deliver an order (minutes).
DELIVERY_MINUTES = float(os.getenv("DELIVERY_MINUTES", "3"))

# Look up plants that are not in our guide on Wikipedia (set to 0 to turn off,
# e.g. when offline). The tests turn it off and fake the answers instead.
GUIDE_WEB_LOOKUP = os.getenv("GUIDE_WEB_LOOKUP", "1") == "1"

PAYMENT_METHODS =["bKash", "Nagad", "Card", "Cash on Delivery"]
