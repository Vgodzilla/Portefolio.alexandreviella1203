"""Configuration centralisée et chemins de l'application."""

from __future__ import annotations

import os
import secrets
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

DATA_DIR = BASE_DIR / "data"
BACKUPS_DIR = DATA_DIR / "backups"
PORTFOLIO_FILE = DATA_DIR / "portfolio.json"
MESSAGES_FILE = DATA_DIR / "messages.json"
AUTH_FILE = DATA_DIR / "admin_auth.json"

STATIC_DIR = BASE_DIR / "static"
DEMO_DIR = STATIC_DIR / "demo"
UPLOADS_DIR = STATIC_DIR / "uploads"
TEMPLATES_DIR = BASE_DIR / "templates"

for _d in (DATA_DIR, BACKUPS_DIR, DEMO_DIR, UPLOADS_DIR):
    _d.mkdir(parents=True, exist_ok=True)

(UPLOADS_DIR / ".gitkeep").touch(exist_ok=True)

SESSION_COOKIE_NAME = "portfolio_admin_session"
SESSION_MAX_AGE_SECONDS = 60 * 60 * 12  # 12 heures

# Fallback dev secret persistant uniquement en mémoire si .env absent
_RUNTIME_SECRET = os.getenv("SESSION_SECRET") or secrets.token_hex(32)
PRODUCTION = os.getenv("PRODUCTION", "false").lower() in ("1", "true", "yes")


def get_session_secret() -> str:
    return os.getenv("SESSION_SECRET") or _RUNTIME_SECRET


ALLOWED_IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg"}
ALLOWED_DOC_EXTENSIONS = {".pdf"}
ALLOWED_MAP_HTML_EXTENSIONS = {".html", ".htm"}
MAX_UPLOAD_SIZE_BYTES = 25 * 1024 * 1024  # 25 Mo
