"""Password, session, and one-time-code helpers."""

from __future__ import annotations

import hashlib
import hmac
import re
import secrets
import time
from typing import Any

PBKDF2_ITERATIONS = 100_000
SESSION_TTL_SECONDS = 24 * 60 * 60
OTP_TTL_SECONDS = 10 * 60


def hash_password(password: str, salt: bytes | None = None) -> tuple[str, str]:
    """Return ``(salt_hex, digest_hex)`` using PBKDF2-HMAC-SHA256."""

    salt = salt or secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS
    )
    return salt.hex(), digest.hex()


def verify_password(password: str, salt_hex: str, expected_hex: str) -> bool:
    try:
        salt = bytes.fromhex(salt_hex)
    except (TypeError, ValueError):
        return False
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS
    )
    return hmac.compare_digest(digest.hex(), expected_hex)


def new_session_token() -> str:
    return secrets.token_urlsafe(32)


def new_otp() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"


def hash_otp(code: str) -> str:
    return hashlib.sha256(code.encode("utf-8")).hexdigest()


def verify_otp(code: str, expected_hash: str) -> bool:
    return hmac.compare_digest(hash_otp(code), expected_hash or "")


def session_expiry(now: float | None = None, ttl: int = SESSION_TTL_SECONDS) -> float:
    return (now if now is not None else time.time()) + ttl


def normalize_username(value: str) -> str:
    return value.strip().lower()


def valid_username(value: str) -> bool:
    return bool(re.fullmatch(r"[A-Za-z0-9_.-]{3,32}", value.strip()))


def valid_email(value: str) -> bool:
    return bool(re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", value.strip()))


def password_problems(password: str) -> list[str]:
    problems: list[str] = []
    if len(password) < 8:
        problems.append("Password must contain at least 8 characters.")
    if len(password) > 128:
        problems.append("Password must contain at most 128 characters.")
    if not re.search(r"[A-Za-z]", password):
        problems.append("Password must contain at least one letter.")
    if not re.search(r"\d", password):
        problems.append("Password must contain at least one digit.")
    return problems


def public_user(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": row["id"],
        "username": row["username"],
        "email": row["email"],
        "full_name": row.get("full_name", ""),
        "phone": row.get("phone", ""),
        "created_at": row.get("created_at"),
        "updated_at": row.get("updated_at"),
    }


def mask_email(email: str) -> str:
    if "@" not in email:
        return email[:2] + "***"
    local, domain = email.split("@", 1)
    visible = local[:2] if len(local) > 2 else local[:1]
    return f"{visible}***@{domain}"
