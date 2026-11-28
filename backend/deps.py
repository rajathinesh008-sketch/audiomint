"""FastAPI dependencies for settings, database access, and sessions."""

from __future__ import annotations

import time
from typing import Any

from fastapi import HTTPException, Request, status

from .config import Settings
from .db import Database


def get_settings(request: Request) -> Settings:
    return request.app.state.settings


def get_db(request: Request) -> Database:
    return request.app.state.db


def extract_token(request: Request) -> str:
    header = request.headers.get("authorization", "")
    if header.lower().startswith("bearer "):
        return header[7:].strip()
    header_token = request.headers.get("x-session-token", "").strip()
    if header_token:
        return header_token
    return request.cookies.get("audiomind_session", "").strip()


async def optional_user(request: Request) -> dict[str, Any] | None:
    token = extract_token(request)
    if not token:
        return None
    db: Database = request.app.state.db
    row = await db.fetchone(
        """
        SELECT u.*, s.token AS session_token, s.expires_at AS session_expires_at,
               s.revoked AS session_revoked
        FROM sessions s
        JOIN users u ON u.id = s.user_id
        WHERE s.token = ?
        """,
        (token,),
    )
    if not row:
        return None
    if row["session_revoked"] or float(row["session_expires_at"]) < time.time():
        return None
    return row


async def current_user(request: Request) -> dict[str, Any]:
    user = await optional_user(request)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="A valid session is required.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


def client_metadata(request: Request) -> tuple[str, str]:
    agent = request.headers.get("user-agent", "")[:300]
    ip = request.client.host if request.client else ""
    return agent, ip
