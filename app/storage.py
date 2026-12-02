"""Persistance atomique des données structurées JSON et gestion des messages de contact."""

from __future__ import annotations

import json
import os
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock

from app.config import BACKUPS_DIR, MESSAGES_FILE, PORTFOLIO_FILE
from app.models import ContactMessageIn, ContactMessageRecord, PortfolioData

_DATA_LOCK = Lock()
_MESSAGES_LOCK = Lock()
_MAX_BACKUPS = 15


def _atomic_write_json(target: Path, payload: object) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{target.stem}_", suffix=".tmp", dir=str(target.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        os.replace(tmp_name, target)
    except Exception:
        if os.path.exists(tmp_name):
            os.remove(tmp_name)
        raise


def _create_backup_if_exists() -> None:
    if not PORTFOLIO_FILE.exists():
        return
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    backup_path = BACKUPS_DIR / f"portfolio_{stamp}.json"
    backup_path.write_text(PORTFOLIO_FILE.read_text(encoding="utf-8"), encoding="utf-8")
    backups = sorted(BACKUPS_DIR.glob("portfolio_*.json"))
    if len(backups) > _MAX_BACKUPS:
        for old in backups[: len(backups) - _MAX_BACKUPS]:
            old.unlink(missing_ok=True)


def load_portfolio() -> PortfolioData:
    """Charge le portfolio depuis data/portfolio.json, ou génère les données de démo si absent."""
    from app.seed_data import ensure_demo_assets, get_default_portfolio

    with _DATA_LOCK:
        ensure_demo_assets()
        if not PORTFOLIO_FILE.exists():
            default_data = get_default_portfolio()
            _atomic_write_json(PORTFOLIO_FILE, default_data.model_dump())
            return default_data

        raw = json.loads(PORTFOLIO_FILE.read_text(encoding="utf-8"))
        return PortfolioData.model_validate(raw)


def save_portfolio(data: PortfolioData) -> PortfolioData:
    """Sauvegarde atomiquement les données validées avec rotation de backup."""
    validated = PortfolioData.model_validate(data)
    with _DATA_LOCK:
        _create_backup_if_exists()
        _atomic_write_json(PORTFOLIO_FILE, validated.model_dump())
    return validated


def reset_to_demo() -> PortfolioData:
    """Restaure les données de démonstration (avec backup préalable)."""
    from app.seed_data import ensure_demo_assets, get_default_portfolio

    with _DATA_LOCK:
        ensure_demo_assets()
        _create_backup_if_exists()
        demo = get_default_portfolio()
        _atomic_write_json(PORTFOLIO_FILE, demo.model_dump())
        return demo


def load_messages() -> list[ContactMessageRecord]:
    with _MESSAGES_LOCK:
        if not MESSAGES_FILE.exists():
            return []
        raw = json.loads(MESSAGES_FILE.read_text(encoding="utf-8"))
        return [ContactMessageRecord.model_validate(item) for item in raw]


def append_message(msg_in: ContactMessageIn) -> ContactMessageRecord:
    record = ContactMessageRecord(
        id=str(uuid.uuid4())[:8],
        created_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        read=False,
        **msg_in.model_dump(),
    )
    with _MESSAGES_LOCK:
        current = []
        if MESSAGES_FILE.exists():
            current = json.loads(MESSAGES_FILE.read_text(encoding="utf-8"))
        current.insert(0, record.model_dump())
        _atomic_write_json(MESSAGES_FILE, current)
    return record


def toggle_message_read(msg_id: str, read: bool) -> list[ContactMessageRecord]:
    with _MESSAGES_LOCK:
        if not MESSAGES_FILE.exists():
            return []
        current = json.loads(MESSAGES_FILE.read_text(encoding="utf-8"))
        for item in current:
            if item.get("id") == msg_id:
                item["read"] = read
        _atomic_write_json(MESSAGES_FILE, current)
        return [ContactMessageRecord.model_validate(item) for item in current]


def delete_message(msg_id: str) -> list[ContactMessageRecord]:
    with _MESSAGES_LOCK:
        if not MESSAGES_FILE.exists():
            return []
        current = json.loads(MESSAGES_FILE.read_text(encoding="utf-8"))
        filtered = [item for item in current if item.get("id") != msg_id]
        _atomic_write_json(MESSAGES_FILE, filtered)
        return [ContactMessageRecord.model_validate(item) for item in filtered]
