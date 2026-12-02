"""Sécurité de l'espace d'administration : hachage PBKDF2, cookies signés et anti-bruteforce."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import secrets
import time
from collections import defaultdict
from threading import Lock
from typing import Optional

from fastapi import Request

from app.config import AUTH_FILE, SESSION_COOKIE_NAME, SESSION_MAX_AGE_SECONDS, get_session_secret

_PBKDF2_ITERATIONS = 260_000
_LOGIN_ATTEMPTS: dict[str, list[float]] = defaultdict(list)
_ATTEMPT_LOCK = Lock()
_MAX_ATTEMPTS_PER_WINDOW = 8
_WINDOW_SECONDS = 300  # 5 minutes


def hash_password(password: str, salt: Optional[bytes] = None) -> str:
    """Retourne un hash PBKDF2-HMAC-SHA256 encodé sous la forme pbkdf2$iter$salt$hash."""
    if salt is None:
        salt = secrets.token_bytes(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, _PBKDF2_ITERATIONS)
    salt_b64 = base64.urlsafe_b64encode(salt).decode("ascii")
    dk_b64 = base64.urlsafe_b64encode(dk).decode("ascii")
    return f"pbkdf2_sha256${_PBKDF2_ITERATIONS}${salt_b64}${dk_b64}"


def verify_password_hash(password: str, stored_hash: str) -> bool:
    """Vérifie un mot de passe face à un hash PBKDF2 stocké."""
    try:
        algo, iters_str, salt_b64, dk_b64 = stored_hash.split("$", 3)
        if algo != "pbkdf2_sha256":
            return False
        iters = int(iters_str)
        salt = base64.urlsafe_b64decode(salt_b64.encode("ascii"))
        expected_dk = base64.urlsafe_b64decode(dk_b64.encode("ascii"))
        actual_dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iters)
        return hmac.compare_digest(actual_dk, expected_dk)
    except Exception:
        return False


def is_admin_configured() -> bool:
    """Indique si un mot de passe administrateur est défini (env ou fichier local)."""
    if os.getenv("ADMIN_PASSWORD_HASH") or os.getenv("ADMIN_PASSWORD"):
        return True
    if AUTH_FILE.exists():
        try:
            data = json.loads(AUTH_FILE.read_text(encoding="utf-8"))
            return bool(data.get("password_hash"))
        except Exception:
            return False
    return False


def set_admin_password(password: str) -> None:
    """Enregistre le hash du mot de passe administrateur dans data/admin_auth.json."""
    if len(password) < 8:
        raise ValueError("Le mot de passe doit contenir au moins 8 caractères.")
    payload = {
        "password_hash": hash_password(password),
        "updated_at": int(time.time()),
    }
    AUTH_FILE.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def verify_admin_credentials(password: str) -> bool:
    """Vérifie le mot de passe administrateur (priorité : ADMIN_PASSWORD_HASH > ADMIN_PASSWORD > AUTH_FILE)."""
    env_hash = os.getenv("ADMIN_PASSWORD_HASH")
    if env_hash:
        return verify_password_hash(password, env_hash)

    env_plain = os.getenv("ADMIN_PASSWORD")
    if env_plain:
        return hmac.compare_digest(password.encode("utf-8"), env_plain.encode("utf-8"))

    if AUTH_FILE.exists():
        try:
            data = json.loads(AUTH_FILE.read_text(encoding="utf-8"))
            stored_hash = data.get("password_hash", "")
            return bool(stored_hash) and verify_password_hash(password, stored_hash)
        except Exception:
            return False

    return False


def check_rate_limit(client_ip: str) -> tuple[bool, int]:
    """Vérifie et enregistre les tentatives de connexion pour limiter le brute-force."""
    now = time.time()
    with _ATTEMPT_LOCK:
        recent = [ts for ts in _LOGIN_ATTEMPTS[client_ip] if now - ts < _WINDOW_SECONDS]
        _LOGIN_ATTEMPTS[client_ip] = recent
        if len(recent) >= _MAX_ATTEMPTS_PER_WINDOW:
            retry_after = int(_WINDOW_SECONDS - (now - recent[0])) + 1
            return False, max(retry_after, 1)
        return True, 0


def record_failed_login(client_ip: str) -> None:
    with _ATTEMPT_LOCK:
        _LOGIN_ATTEMPTS[client_ip].append(time.time())


def clear_login_attempts(client_ip: str) -> None:
    with _ATTEMPT_LOCK:
        _LOGIN_ATTEMPTS.pop(client_ip, None)


def create_session_token(subject: str = "admin") -> str:
    """Génère un token signé HMAC-SHA256 avec expiration."""
    exp = int(time.time()) + SESSION_MAX_AGE_SECONDS
    nonce = secrets.token_hex(8)
    payload_bytes = json.dumps({"sub": subject, "exp": exp, "nonce": nonce}, separators=(",", ":")).encode("utf-8")
    payload_b64 = base64.urlsafe_b64encode(payload_bytes).decode("ascii")
    sig = hmac.new(get_session_secret().encode("utf-8"), payload_b64.encode("ascii"), hashlib.sha256).hexdigest()
    return f"{payload_b64}.{sig}"


def verify_session_token(token: Optional[str]) -> bool:
    """Vérifie l'authenticité et l'expiration d'un cookie de session."""
    if not token or "." not in token:
        return False
    try:
        payload_b64, sig = token.rsplit(".", 1)
        expected_sig = hmac.new(
            get_session_secret().encode("utf-8"),
            payload_b64.encode("ascii"),
            hashlib.sha256,
        ).hexdigest()
        if not hmac.compare_digest(sig, expected_sig):
            return False
        payload = json.loads(base64.urlsafe_b64decode(payload_b64.encode("ascii")).decode("utf-8"))
        if int(payload.get("exp", 0)) < int(time.time()):
            return False
        return payload.get("sub") == "admin"
    except Exception:
        return False


def is_authenticated_request(request: Request) -> bool:
    token = request.cookies.get(SESSION_COOKIE_NAME)
    return verify_session_token(token)
