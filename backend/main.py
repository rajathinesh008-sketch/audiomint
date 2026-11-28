"""AudioMind FastAPI application.

The route layer exposes authentication, profile, settings, audio input, jobs,
history, export, emergency events, notifications, and health endpoints.  The
analysis work is delegated to the nine-stage pipeline in
``backend.services.pipeline``.
"""

from __future__ import annotations

import csv
import io
import json
import mimetypes
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any
from uuid import uuid4

from fastapi import (
    BackgroundTasks,
    Depends,
    FastAPI,
    File,
    Form,
    HTTPException,
    Query,
    Request,
    Response,
    UploadFile,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from .config import Settings
from .db import Database, dump_json, load_json
from .deps import client_metadata, current_user, extract_token, get_db, get_settings, optional_user
from .models import (
    JobCreateRequest,
    LoginRequest,
    NotificationRequest,
    OTPVerify,
    PasswordChange,
    PasswordResetRequest,
    PasswordResetVerify,
    ProfileUpdate,
    RegisterRequest,
    SettingsUpdate,
    TestNotificationRequest,
)
from .security import (
    hash_otp,
    hash_password,
    new_otp,
    new_session_token,
    public_user,
    session_expiry,
    verify_otp,
    verify_password,
)
from .services import audio as audio_service
from .services import notifications as notification_service
from .services.pipeline import Pipeline


STAGE_LABELS = {
    "queued": "Queued",
    "preprocessing": "Preprocessing and acoustic analysis",
    "speech_recognition": "Speech recognition",
    "speaker_analysis": "Speaker analysis",
    "sound_events": "Sound event classification",
    "music_analysis": "Music analysis",
    "source_separation": "Source separation",
    "context": "Contextual understanding",
    "risk_assessment": "Emergency risk assessment",
    "notification": "Notification dispatch",
    "completed": "Completed",
    "failed": "Failed",
}


def _public_settings(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "notification_mode": row.get("notification_mode", "simulation"),
        "email_enabled": bool(row.get("email_enabled", 1)),
        "sms_enabled": bool(row.get("sms_enabled", 0)),
        "voice_enabled": bool(row.get("voice_enabled", 0)),
        "email_recipient": row.get("email_recipient", ""),
        "sms_recipient": row.get("sms_recipient", ""),
        "voice_recipient": row.get("voice_recipient", ""),
        "auto_notify_severity": row.get("auto_notify_severity", "WARNING"),
        "theme": row.get("theme", "dark"),
    }


def _public_audio(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": row["id"],
        "filename": row["filename"],
        "title": row["title"],
        "source": row["source"],
        "mime_type": row["mime_type"],
        "size_bytes": row["size_bytes"],
        "duration_seconds": row["duration_seconds"],
        "created_at": row["created_at"],
        "url": f"/api/audio/{row['id']}/file",
        "waveform_url": f"/api/audio/{row['id']}/waveform",
    }


async def _ensure_settings(db: Database, user_id: int) -> dict[str, Any]:
    row = await db.fetchone("SELECT * FROM user_settings WHERE user_id = ?", (user_id,))
    if row:
        return row
    now = time.time()
    await db.execute(
        """
        INSERT INTO user_settings (user_id, notification_mode, email_enabled, sms_enabled,
            voice_enabled, email_recipient, sms_recipient, voice_recipient,
            auto_notify_severity, theme, created_at, updated_at)
        VALUES (?, 'simulation', 1, 0, 0, '', '', '', 'WARNING', 'dark', ?, ?)
        """,
        (user_id, now, now),
    )
    return await db.fetchone("SELECT * FROM user_settings WHERE user_id = ?", (user_id,)) or {}


async def _audio_or_404(db: Database, audio_id: int, user_id: int) -> dict[str, Any]:
    row = await db.fetchone(
        "SELECT * FROM audio_records WHERE id = ? AND user_id = ?", (audio_id, user_id)
    )
    if not row:
        raise HTTPException(status_code=404, detail="Audio record not found.")
    return row


async def _job_or_404(db: Database, job_id: int, user_id: int) -> dict[str, Any]:
    row = await db.fetchone(
        "SELECT * FROM jobs WHERE id = ? AND user_id = ?", (job_id, user_id)
    )
    if not row:
        raise HTTPException(status_code=404, detail="Analysis job not found.")
    return row


async def _event_or_404(db: Database, event_id: int, user_id: int) -> dict[str, Any]:
    row = await db.fetchone(
        "SELECT * FROM emergency_events WHERE id = ? AND user_id = ?", (event_id, user_id)
    )
    if not row:
        raise HTTPException(status_code=404, detail="Emergency event not found.")
    return row


def _job_payload(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": row["id"],
        "audio_id": row["audio_id"],
        "status": row["status"],
        "stage": row["stage"],
        "stage_label": STAGE_LABELS.get(row["stage"], row["stage"]),
        "progress": row["progress"],
        "error": row["error"],
        "warnings": load_json(row.get("warnings_json"), []),
        "created_at": row["created_at"],
        "started_at": row.get("started_at"),
        "completed_at": row.get("completed_at"),
    }


def _session_payload(user: dict[str, Any], token: str, expires_at: float) -> dict[str, Any]:
    return {
        "user": public_user(user),
        "token": token,
        "expires_at": expires_at,
        "token_type": "Bearer",
    }


def _set_session_cookie(response: Response, token: str, settings: Settings) -> None:
    response.set_cookie(
        "audiomind_session",
        token,
        max_age=settings.session_ttl_seconds,
        httponly=True,
        samesite="lax",
        secure=settings.environment == "production",
    )


async def _store_audio(
    *,
    file: UploadFile,
    user: dict[str, Any],
    db: Database,
    settings: Settings,
    source: str,
    title: str,
) -> tuple[dict[str, Any], dict[str, Any]]:
    original = Path(file.filename or ("recording.wav" if source == "recording" else "audio.wav")).name
    suffix = Path(original).suffix.lower()
    if suffix not in settings.allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported audio format '{suffix or 'unknown'}'. Allowed: {', '.join(settings.allowed_extensions)}.",
        )
    stored_name = f"{uuid4().hex}{suffix}"
    target = settings.upload_dir / stored_name
    size = 0
    try:
        with target.open("wb") as output:
            while True:
                chunk = await file.read(1024 * 1024)
                if not chunk:
                    break
                size += len(chunk)
                if size > settings.max_upload_bytes:
                    output.close()
                    target.unlink(missing_ok=True)
                    raise HTTPException(status_code=413, detail="Audio file exceeds the upload limit.")
                output.write(chunk)
    except HTTPException:
        raise
    except Exception as exc:  # noqa: BLE001
        target.unlink(missing_ok=True)
        raise HTTPException(status_code=500, detail=f"Could not store the upload: {exc}") from exc
    finally:
        await file.close()

    if size == 0:
        target.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail="The uploaded audio file is empty.")

    metadata = audio_service.probe_metadata(target)
    if metadata["duration_seconds"] <= 0:
        try:
            samples, sample_rate = audio_service.read_audio(target, max_seconds=settings.max_analysis_seconds)
            metadata = {
                "duration_seconds": round(samples.size / float(sample_rate), 3),
                "sample_rate": sample_rate,
                "channels": 1,
            }
        except Exception as exc:  # noqa: BLE001
            target.unlink(missing_ok=True)
            raise HTTPException(status_code=400, detail=f"Unable to decode the audio file: {exc}") from exc

    now = time.time()
    audio_id = await db.execute(
        """
        INSERT INTO audio_records (user_id, filename, stored_name, stored_path, source,
            mime_type, size_bytes, duration_seconds, title, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            int(user["id"]),
            original,
            stored_name,
            str(target),
            source,
            file.content_type or mimetypes.guess_type(original)[0] or "application/octet-stream",
            size,
            metadata["duration_seconds"],
            title.strip() or Path(original).stem,
            now,
        ),
    )
    job_id = await db.execute(
        "INSERT INTO jobs (audio_id, user_id, status, stage, progress, created_at) VALUES (?, ?, 'queued', 'queued', 0, ?)",
        (audio_id, int(user["id"]), now),
    )
    audio_row = await db.fetchone("SELECT * FROM audio_records WHERE id = ?", (audio_id,))
    job_row = await db.fetchone("SELECT * FROM jobs WHERE id = ?", (job_id,))
    return audio_row or {}, job_row or {}


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings.from_env()
    settings.ensure_directories()
    db = Database(settings.database_path)
    pipeline = Pipeline(settings, db)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        await db.initialize()
        await db.execute(
            "DELETE FROM sessions WHERE expires_at < ? OR revoked = 1", (time.time(),)
        )
        yield

    app = FastAPI(
        title="AudioMind API",
        version="1.0.0",
        description="Context-aware audio intelligence and explainable emergency detection.",
        lifespan=lifespan,
    )
    app.state.settings = settings
    app.state.db = db
    app.state.pipeline = pipeline

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.mount("/uploads", StaticFiles(directory=str(settings.upload_dir)), name="uploads")
    app.mount("/separated", StaticFiles(directory=str(settings.separated_dir)), name="separated")

    # ------------------------------------------------------------------
    # Health and authentication
    # ------------------------------------------------------------------

    @app.get("/api/health")
    async def health(request: Request) -> dict[str, Any]:
        database: Database = request.app.state.db
        users = await database.scalar("SELECT COUNT(*) FROM users") or 0
        return {
            "status": "ok",
            "service": settings.app_name,
            "version": app.version,
            "users": int(users),
            "ai_mode": settings.ai_mode,
            "gemini_configured": settings.gemini_enabled,
            "notification_mode": settings.notification_mode,
            "demo_mode": settings.demo_mode,
            "timestamp": time.time(),
        }

    @app.post("/api/auth/register", status_code=201)
    async def register(
        payload: RegisterRequest,
        response: Response,
        request: Request,
        db: Database = Depends(get_db),
        settings: Settings = Depends(get_settings),
    ) -> dict[str, Any]:
        existing = await db.fetchone(
            "SELECT id FROM users WHERE username = ? OR email = ?",
            (payload.username, payload.email),
        )
        if existing:
            raise HTTPException(status_code=409, detail="An account with that username or email already exists.")
        salt, digest = hash_password(payload.password)
        now = time.time()
        user_id = await db.execute(
            """
            INSERT INTO users (username, email, password_hash, password_salt, full_name,
                phone, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                payload.username,
                payload.email,
                digest,
                salt,
                payload.full_name.strip(),
                payload.phone.strip(),
                now,
                now,
            ),
        )
        await _ensure_settings(db, user_id)
        token = new_session_token()
        expires_at = session_expiry(now, settings.session_ttl_seconds)
        agent, ip = client_metadata(request)
        await db.execute(
            "INSERT INTO sessions (token, user_id, created_at, expires_at, user_agent, ip_address) VALUES (?, ?, ?, ?, ?, ?)",
            (token, user_id, now, expires_at, agent, ip),
        )
        user = await db.fetchone("SELECT * FROM users WHERE id = ?", (user_id,))
        _set_session_cookie(response, token, settings)
        return _session_payload(user or {}, token, expires_at)

    @app.post("/api/auth/login")
    async def login(
        payload: LoginRequest,
        response: Response,
        request: Request,
        db: Database = Depends(get_db),
        settings: Settings = Depends(get_settings),
    ) -> dict[str, Any]:
        identifier = payload.username.strip()
        user = await db.fetchone(
            "SELECT * FROM users WHERE username = ? OR email = ?", (identifier, identifier.lower())
        )
        if not user or not verify_password(payload.password, user["password_salt"], user["password_hash"]):
            raise HTTPException(status_code=401, detail="Invalid username or password.")
        token = new_session_token()
        now = time.time()
        expires_at = session_expiry(now, settings.session_ttl_seconds)
        agent, ip = client_metadata(request)
        await db.execute(
            "INSERT INTO sessions (token, user_id, created_at, expires_at, user_agent, ip_address) VALUES (?, ?, ?, ?, ?, ?)",
            (token, user["id"], now, expires_at, agent, ip),
        )
        _set_session_cookie(response, token, settings)
        return _session_payload(user, token, expires_at)

    @app.post("/api/auth/logout")
    async def logout(
        request: Request,
        response: Response,
        db: Database = Depends(get_db),
        user: dict[str, Any] = Depends(current_user),
    ) -> dict[str, Any]:
        token = extract_token(request)
        await db.execute("UPDATE sessions SET revoked = 1 WHERE token = ?", (token,))
        response.delete_cookie("audiomind_session")
        return {"message": "Session ended."}

    @app.get("/api/auth/me")
    async def me(user: dict[str, Any] = Depends(current_user)) -> dict[str, Any]:
        return {"user": public_user(user)}

    @app.post("/api/auth/password-reset/request")
    async def password_reset_request(
        payload: PasswordResetRequest,
        db: Database = Depends(get_db),
        settings: Settings = Depends(get_settings),
    ) -> dict[str, Any]:
        identifier = payload.identifier.strip()
        user = await db.fetchone(
            "SELECT * FROM users WHERE username = ? OR email = ?", (identifier, identifier.lower())
        )
        if not user:
            return {
                "message": "If the account exists, a reset code has been issued.",
                "expires_in": 600,
            }
        code = new_otp()
        now = time.time()
        await db.execute(
            "UPDATE users SET reset_code_hash = ?, reset_expires = ?, updated_at = ? WHERE id = ?",
            (hash_otp(code), now + 600, now, user["id"]),
        )
        body = (
            f"AudioMind password reset\n\n"
            f"Your one-time reset code is: {code}\n\n"
            "The code expires in 10 minutes. If you did not request a reset, ignore this message."
        )
        delivery = notification_service._email(
            settings,
            user["email"],
            "AudioMind password reset code",
            body,
            simulation=not settings.live_notifications_enabled,
        )
        result: dict[str, Any] = {
            "message": "If the account exists, a reset code has been issued.",
            "expires_in": 600,
            "delivery": delivery,
        }
        if settings.otp_debug or settings.demo_mode:
            result["debug_code"] = code
        return result

    @app.post("/api/auth/password-reset/verify")
    async def password_reset_verify(
        payload: PasswordResetVerify,
        db: Database = Depends(get_db),
    ) -> dict[str, Any]:
        identifier = payload.identifier.strip()
        user = await db.fetchone(
            "SELECT * FROM users WHERE username = ? OR email = ?", (identifier, identifier.lower())
        )
        if not user or not user["reset_code_hash"]:
            raise HTTPException(status_code=400, detail="The reset code is invalid or has expired.")
        if float(user["reset_expires"] or 0) < time.time() or not verify_otp(payload.code, user["reset_code_hash"]):
            raise HTTPException(status_code=400, detail="The reset code is invalid or has expired.")
        salt, digest = hash_password(payload.new_password)
        now = time.time()
        await db.execute(
            "UPDATE users SET password_hash = ?, password_salt = ?, reset_code_hash = '', reset_expires = 0, updated_at = ? WHERE id = ?",
            (digest, salt, now, user["id"]),
        )
        await db.execute("UPDATE sessions SET revoked = 1 WHERE user_id = ?", (user["id"],))
        return {"message": "Password updated. Please sign in with the new password."}

    @app.post("/api/auth/otp/verify")
    async def otp_verify(
        payload: OTPVerify,
        db: Database = Depends(get_db),
    ) -> dict[str, Any]:
        identifier = payload.identifier.strip()
        user = await db.fetchone(
            "SELECT * FROM users WHERE username = ? OR email = ?", (identifier, identifier.lower())
        )
        if not user or float(user["reset_expires"] or 0) < time.time() or not verify_otp(payload.code, user["reset_code_hash"]):
            raise HTTPException(status_code=400, detail="The one-time code is invalid or has expired.")
        return {"valid": True, "message": "The one-time code is valid."}

    # ------------------------------------------------------------------
    # Profile and settings
    # ------------------------------------------------------------------

    @app.get("/api/profile")
    async def get_profile(user: dict[str, Any] = Depends(current_user)) -> dict[str, Any]:
        return {"user": public_user(user)}

    @app.put("/api/profile")
    async def update_profile(
        payload: ProfileUpdate,
        db: Database = Depends(get_db),
        user: dict[str, Any] = Depends(current_user),
    ) -> dict[str, Any]:
        fields: list[str] = []
        values: list[Any] = []
        if payload.full_name is not None:
            fields.append("full_name = ?")
            values.append(payload.full_name.strip())
        if payload.phone is not None:
            fields.append("phone = ?")
            values.append(payload.phone.strip())
        if payload.email is not None and payload.email != user["email"]:
            existing = await db.fetchone("SELECT id FROM users WHERE email = ? AND id != ?", (payload.email, user["id"]))
            if existing:
                raise HTTPException(status_code=409, detail="That email address is already in use.")
            fields.append("email = ?")
            values.append(payload.email)
        if fields:
            fields.append("updated_at = ?")
            values.append(time.time())
            values.append(user["id"])
            await db.execute(f"UPDATE users SET {', '.join(fields)} WHERE id = ?", values)
        updated = await db.fetchone("SELECT * FROM users WHERE id = ?", (user["id"],))
        return {"user": public_user(updated or user)}

    @app.post("/api/profile/password")
    async def change_password(
        payload: PasswordChange,
        db: Database = Depends(get_db),
        user: dict[str, Any] = Depends(current_user),
    ) -> dict[str, Any]:
        if not verify_password(payload.current_password, user["password_salt"], user["password_hash"]):
            raise HTTPException(status_code=400, detail="The current password is incorrect.")
        salt, digest = hash_password(payload.new_password)
        await db.execute(
            "UPDATE users SET password_hash = ?, password_salt = ?, updated_at = ? WHERE id = ?",
            (digest, salt, time.time(), user["id"]),
        )
        await db.execute(
            "UPDATE sessions SET revoked = 1 WHERE user_id = ? AND token != ?",
            (user["id"], user["session_token"]),
        )
        return {"message": "Password changed."}

    @app.get("/api/settings")
    async def get_settings_route(
        db: Database = Depends(get_db),
        user: dict[str, Any] = Depends(current_user),
    ) -> dict[str, Any]:
        row = await _ensure_settings(db, int(user["id"]))
        return {"settings": _public_settings(row)}

    @app.put("/api/settings")
    async def update_settings_route(
        payload: SettingsUpdate,
        db: Database = Depends(get_db),
        user: dict[str, Any] = Depends(current_user),
    ) -> dict[str, Any]:
        row = await _ensure_settings(db, int(user["id"]))
        updates = payload.model_dump(exclude_unset=True)
        if not updates:
            return {"settings": _public_settings(row)}
        fields: list[str] = []
        values: list[Any] = []
        for key, value in updates.items():
            if value is None:
                continue
            fields.append(f"{key} = ?")
            values.append(int(value) if isinstance(value, bool) else value)
        if fields:
            fields.append("updated_at = ?")
            values.append(time.time())
            values.append(user["id"])
            await db.execute(f"UPDATE user_settings SET {', '.join(fields)} WHERE user_id = ?", values)
        updated = await db.fetchone("SELECT * FROM user_settings WHERE user_id = ?", (user["id"],))
        return {"settings": _public_settings(updated or row)}

    # ------------------------------------------------------------------
    # Audio input and jobs
    # ------------------------------------------------------------------

    @app.post("/api/audio/upload", status_code=201)
    async def upload_audio(
        background_tasks: BackgroundTasks,
        file: UploadFile = File(...),
        title: str = Form(""),
        db: Database = Depends(get_db),
        settings: Settings = Depends(get_settings),
        user: dict[str, Any] = Depends(current_user),
    ) -> dict[str, Any]:
        audio_row, job_row = await _store_audio(
            file=file, user=user, db=db, settings=settings, source="upload", title=title
        )
        background_tasks.add_task(pipeline.run, int(job_row["id"]))
        return {"audio": _public_audio(audio_row), "job": _job_payload(job_row)}

    @app.post("/api/audio/record", status_code=201)
    async def record_audio(
        background_tasks: BackgroundTasks,
        file: UploadFile = File(...),
        title: str = Form(""),
        db: Database = Depends(get_db),
        settings: Settings = Depends(get_settings),
        user: dict[str, Any] = Depends(current_user),
    ) -> dict[str, Any]:
        audio_row, job_row = await _store_audio(
            file=file, user=user, db=db, settings=settings, source="recording", title=title
        )
        background_tasks.add_task(pipeline.run, int(job_row["id"]))
        return {"audio": _public_audio(audio_row), "job": _job_payload(job_row)}

    @app.get("/api/audio/{audio_id}")
    async def get_audio(
        audio_id: int,
        db: Database = Depends(get_db),
        user: dict[str, Any] = Depends(current_user),
    ) -> dict[str, Any]:
        row = await _audio_or_404(db, audio_id, int(user["id"]))
        return {"audio": _public_audio(row)}

    @app.get("/api/audio/{audio_id}/file")
    async def get_audio_file(
        audio_id: int,
        db: Database = Depends(get_db),
        user: dict[str, Any] = Depends(current_user),
    ) -> FileResponse:
        row = await _audio_or_404(db, audio_id, int(user["id"]))
        path = Path(row["stored_path"])
        if not path.exists():
            raise HTTPException(status_code=404, detail="The stored audio file is missing.")
        media = row["mime_type"] or mimetypes.guess_type(row["filename"])[0] or "application/octet-stream"
        return FileResponse(path, media_type=media, filename=row["filename"])

    @app.get("/api/audio/{audio_id}/waveform")
    async def get_waveform(
        audio_id: int,
        buckets: int = Query(default=480, ge=32, le=1200),
        db: Database = Depends(get_db),
        settings: Settings = Depends(get_settings),
        user: dict[str, Any] = Depends(current_user),
    ) -> dict[str, Any]:
        row = await _audio_or_404(db, audio_id, int(user["id"]))
        path = row["stored_path"]
        jobs = await db.fetchall(
            "SELECT id FROM jobs WHERE audio_id = ? AND status = 'completed' ORDER BY id DESC LIMIT 1",
            (audio_id,),
        )
        if jobs:
            candidate = settings.normalized_dir / f"job_{jobs[0]['id']}.wav"
            if candidate.exists():
                path = str(candidate)
        try:
            samples, sample_rate = audio_service.read_audio(
                path, max_seconds=settings.max_analysis_seconds
            )
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(status_code=422, detail=f"Waveform unavailable: {exc}") from exc
        return {
            "audio_id": audio_id,
            "duration_seconds": round(samples.size / float(sample_rate), 3),
            "sample_rate": sample_rate,
            "envelope": audio_service.waveform_envelope(samples, buckets),
        }

    @app.post("/api/jobs", status_code=201)
    async def create_job(
        payload: JobCreateRequest,
        background_tasks: BackgroundTasks,
        db: Database = Depends(get_db),
        user: dict[str, Any] = Depends(current_user),
    ) -> dict[str, Any]:
        await _audio_or_404(db, payload.audio_id, int(user["id"]))
        now = time.time()
        job_id = await db.execute(
            "INSERT INTO jobs (audio_id, user_id, status, stage, progress, created_at) VALUES (?, ?, 'queued', 'queued', 0, ?)",
            (payload.audio_id, int(user["id"]), now),
        )
        background_tasks.add_task(pipeline.run, job_id)
        row = await db.fetchone("SELECT * FROM jobs WHERE id = ?", (job_id,))
        return {"job": _job_payload(row or {})}

    @app.get("/api/jobs/{job_id}")
    async def get_job(
        job_id: int,
        db: Database = Depends(get_db),
        user: dict[str, Any] = Depends(current_user),
    ) -> dict[str, Any]:
        row = await _job_or_404(db, job_id, int(user["id"]))
        result = await db.fetchone("SELECT id FROM analysis_results WHERE job_id = ?", (job_id,))
        return {"job": _job_payload(row), "result_ready": bool(result)}

    @app.get("/api/jobs/{job_id}/result")
    async def get_job_result(
        job_id: int,
        db: Database = Depends(get_db),
        user: dict[str, Any] = Depends(current_user),
    ) -> dict[str, Any]:
        job = await _job_or_404(db, job_id, int(user["id"]))
        report = await pipeline.build_report(job_id, int(user["id"]))
        if not report or not report.get("analysis"):
            if job["status"] == "failed":
                raise HTTPException(status_code=422, detail=job["error"] or "Analysis failed.")
            raise HTTPException(status_code=409, detail="The analysis is not complete yet.")
        return report

    @app.get("/api/jobs/{job_id}/stems")
    async def get_job_stems(
        job_id: int,
        db: Database = Depends(get_db),
        user: dict[str, Any] = Depends(current_user),
    ) -> dict[str, Any]:
        await _job_or_404(db, job_id, int(user["id"]))
        report = await pipeline.build_report(job_id, int(user["id"]))
        if not report or not report.get("analysis"):
            raise HTTPException(status_code=409, detail="The analysis is not complete yet.")
        return {
            "job_id": job_id,
            "mode": report["analysis"]["sources"].get("mode"),
            "engine": report["analysis"]["sources"].get("engine"),
            "stems": report["analysis"]["sources"].get("stems", []),
        }

    @app.get("/api/jobs/{job_id}/stems/{stem_name}")
    async def get_stem_file(
        job_id: int,
        stem_name: str,
        db: Database = Depends(get_db),
        user: dict[str, Any] = Depends(current_user),
    ) -> FileResponse:
        await _job_or_404(db, job_id, int(user["id"]))
        report = await pipeline.build_report(job_id, int(user["id"]))
        if not report or not report.get("analysis"):
            raise HTTPException(status_code=409, detail="The analysis is not complete yet.")
        stems = report["analysis"]["sources"].get("stems", [])
        stem = next((item for item in stems if item.get("name") == stem_name), None)
        if not stem:
            raise HTTPException(status_code=404, detail="Stem not found.")
        path = Path(stem["path"])
        if not path.exists():
            raise HTTPException(status_code=404, detail="The stem file is missing.")
        return FileResponse(path, media_type="audio/wav", filename=path.name)

    # ------------------------------------------------------------------
    # History, export, emergency, notifications
    # ------------------------------------------------------------------

    @app.get("/api/history")
    async def history(
        limit: int = Query(default=50, ge=1, le=200),
        offset: int = Query(default=0, ge=0),
        db: Database = Depends(get_db),
        user: dict[str, Any] = Depends(current_user),
    ) -> dict[str, Any]:
        total = await db.scalar("SELECT COUNT(*) FROM jobs WHERE user_id = ?", (user["id"],)) or 0
        rows = await db.fetchall(
            """
            SELECT j.id, j.status, j.progress, j.created_at, j.completed_at,
                   a.filename, a.title, a.duration_seconds, a.source,
                   r.id AS result_id, e.id AS event_id, e.risk_score, e.severity,
                   e.category, e.notification_status
            FROM jobs j
            JOIN audio_records a ON a.id = j.audio_id
            LEFT JOIN analysis_results r ON r.job_id = j.id
            LEFT JOIN emergency_events e ON e.job_id = j.id
            WHERE j.user_id = ?
            ORDER BY j.created_at DESC
            LIMIT ? OFFSET ?
            """,
            (user["id"], limit, offset),
        )
        items = [
            {
                "job_id": row["id"],
                "status": row["status"],
                "progress": row["progress"],
                "created_at": row["created_at"],
                "completed_at": row["completed_at"],
                "filename": row["filename"],
                "title": row["title"],
                "duration_seconds": row["duration_seconds"],
                "source": row["source"],
                "result_id": row["result_id"],
                "event_id": row["event_id"],
                "risk_score": row["risk_score"],
                "severity": row["severity"],
                "category": row["category"],
                "notification_status": row["notification_status"],
            }
            for row in rows
        ]
        return {"items": items, "total": int(total), "limit": limit, "offset": offset}

    @app.get("/api/history/{job_id}")
    async def history_detail(
        job_id: int,
        db: Database = Depends(get_db),
        user: dict[str, Any] = Depends(current_user),
    ) -> dict[str, Any]:
        await _job_or_404(db, job_id, int(user["id"]))
        report = await pipeline.build_report(job_id, int(user["id"]))
        if not report:
            raise HTTPException(status_code=404, detail="Analysis job not found.")
        return report

    @app.delete("/api/history/{job_id}")
    async def delete_history(
        job_id: int,
        db: Database = Depends(get_db),
        user: dict[str, Any] = Depends(current_user),
    ) -> dict[str, Any]:
        await _job_or_404(db, job_id, int(user["id"]))
        await db.execute("DELETE FROM jobs WHERE id = ? AND user_id = ?", (job_id, user["id"]))
        return {"message": "Analysis deleted from history."}

    def _csv_for(report: dict[str, Any]) -> str:
        analysis = report.get("analysis") or {}
        event = report.get("emergency") or {}
        audio = report.get("audio") or {}
        risk = analysis.get("risk") or {}
        music = analysis.get("music") or {}
        output = io.StringIO()
        writer = csv.writer(output, lineterminator="\n")
        writer.writerow(
            [
                "job_id",
                "filename",
                "title",
                "created_at",
                "duration_seconds",
                "language",
                "transcript",
                "speaker_count",
                "sound_events",
                "music_bpm",
                "music_key",
                "risk_score",
                "severity",
                "category",
                "reasoning",
                "recommended_response",
                "notification_status",
            ]
        )
        writer.writerow(
            [
                report.get("job", {}).get("id"),
                audio.get("filename", ""),
                audio.get("title", ""),
                audio.get("created_at", ""),
                audio.get("duration_seconds", ""),
                analysis.get("language", ""),
                analysis.get("transcript", ""),
                (analysis.get("speakers") or {}).get("count", ""),
                "; ".join(
                    f"{item.get('label')}:{item.get('score')}"
                    for item in (analysis.get("sound_events") or {}).get("top_labels", [])
                ),
                music.get("bpm", ""),
                f"{music.get('key', '')} {music.get('mode', '')}".strip(),
                risk.get("score", event.get("score", "")),
                risk.get("severity", event.get("severity", "")),
                risk.get("category", event.get("category", "")),
                risk.get("reasoning", event.get("reasoning", "")),
                risk.get("recommended_response", event.get("recommended_response", "")),
                event.get("notification_status", ""),
            ]
        )
        return output.getvalue()

    @app.get("/api/export/{job_id}.{fmt}")
    async def export_report(
        job_id: int,
        fmt: str,
        db: Database = Depends(get_db),
        user: dict[str, Any] = Depends(current_user),
    ) -> Response:
        await _job_or_404(db, job_id, int(user["id"]))
        report = await pipeline.build_report(job_id, int(user["id"]))
        if not report or not report.get("analysis"):
            raise HTTPException(status_code=409, detail="The analysis is not complete yet.")
        if fmt.lower() == "csv":
            return Response(
                content=_csv_for(report),
                media_type="text/csv; charset=utf-8",
                headers={"Content-Disposition": f'attachment; filename="audiomind_{job_id}.csv"'},
            )
        if fmt.lower() == "json":
            return Response(
                content=json.dumps(report, ensure_ascii=False, indent=2),
                media_type="application/json",
                headers={"Content-Disposition": f'attachment; filename="audiomind_{job_id}.json"'},
            )
        raise HTTPException(status_code=400, detail="Supported export formats are csv and json.")

    @app.get("/api/emergency/{event_id}")
    async def get_emergency(
        event_id: int,
        db: Database = Depends(get_db),
        user: dict[str, Any] = Depends(current_user),
    ) -> dict[str, Any]:
        event = await _event_or_404(db, event_id, int(user["id"]))
        return {"emergency": Pipeline._public_event(event)}

    @app.get("/api/emergency/by-job/{job_id}")
    async def get_emergency_by_job(
        job_id: int,
        db: Database = Depends(get_db),
        user: dict[str, Any] = Depends(current_user),
    ) -> dict[str, Any]:
        await _job_or_404(db, job_id, int(user["id"]))
        event = await db.fetchone(
            "SELECT * FROM emergency_events WHERE job_id = ? AND user_id = ? ORDER BY id DESC LIMIT 1",
            (job_id, user["id"]),
        )
        if not event:
            raise HTTPException(status_code=404, detail="No emergency event for this job.")
        return {"emergency": Pipeline._public_event(event)}

    @app.post("/api/emergency/{event_id}/acknowledge")
    async def acknowledge_emergency(
        event_id: int,
        db: Database = Depends(get_db),
        user: dict[str, Any] = Depends(current_user),
    ) -> dict[str, Any]:
        await _event_or_404(db, event_id, int(user["id"]))
        await db.execute(
            "UPDATE emergency_events SET acknowledged = 1, updated_at = ? WHERE id = ?",
            (time.time(), event_id),
        )
        event = await db.fetchone("SELECT * FROM emergency_events WHERE id = ?", (event_id,))
        return {"emergency": Pipeline._public_event(event or {})}

    @app.post("/api/notifications/{event_id}/send")
    async def send_notification(
        event_id: int,
        payload: NotificationRequest,
        db: Database = Depends(get_db),
        settings: Settings = Depends(get_settings),
        user: dict[str, Any] = Depends(current_user),
    ) -> dict[str, Any]:
        event = await _event_or_404(db, event_id, int(user["id"]))
        report = await pipeline.build_report(int(event["job_id"]), int(user["id"]))
        if not report or not report.get("analysis"):
            raise HTTPException(status_code=409, detail="The analysis is not available.")
        user_settings = await _ensure_settings(db, int(user["id"]))
        event_payload = {
            "severity": payload.category and event["severity"] or event["severity"],
            "category": payload.category or event["category"],
            "score": event["risk_score"],
            "reasoning": event["reasoning"],
            "recommended_response": event["recommended_response"],
        }
        result = notification_service.dispatch(
            settings,
            user_settings,
            event_payload,
            report["analysis"],
            channels=payload.channels,
            mode=payload.mode,
            message=payload.message,
        )
        await db.execute(
            """
            UPDATE emergency_events SET notification_mode = ?, notification_status = ?,
                notification_log_json = ?, updated_at = ? WHERE id = ?
            """,
            (
                result.get("mode", "simulation"),
                result.get("status", "failed"),
                dump_json(result.get("log", [])),
                time.time(),
                event_id,
            ),
        )
        updated = await db.fetchone("SELECT * FROM emergency_events WHERE id = ?", (event_id,))
        return {
            "notification": result,
            "emergency": Pipeline._public_event(updated or event),
        }

    @app.post("/api/notifications/test")
    async def test_notification(
        payload: TestNotificationRequest,
        db: Database = Depends(get_db),
        settings: Settings = Depends(get_settings),
        user: dict[str, Any] = Depends(current_user),
    ) -> dict[str, Any]:
        user_settings = await _ensure_settings(db, int(user["id"]))
        result = notification_service.dispatch(
            settings,
            user_settings,
            {
                "severity": "INFO",
                "category": "General",
                "score": 25,
                "reasoning": "This is a test notification generated from the settings screen.",
                "recommended_response": "No action is required; this message verifies the notification path.",
            },
            {"context": {"summary": "AudioMind test notification."}},
            channels=payload.channels,
            mode=payload.mode,
        )
        return {"notification": result}

    # ------------------------------------------------------------------
    # Frontend hosting
    # ------------------------------------------------------------------

    @app.get("/")
    async def index() -> Response:
        index_file = settings.frontend_dist / "index.html"
        if index_file.exists():
            return FileResponse(index_file)
        return JSONResponse(
            {
                "service": settings.app_name,
                "message": "AudioMind API is running. The frontend build is not present.",
                "docs": "/docs",
                "health": "/api/health",
            }
        )

    @app.get("/{path:path}")
    async def spa_fallback(path: str) -> Response:
        if path.startswith("api/") or path in {"docs", "openapi.json", "redoc"}:
            raise HTTPException(status_code=404, detail="Not found.")
        dist = settings.frontend_dist.resolve()
        candidate = (dist / path).resolve()
        if candidate.is_relative_to(dist) and candidate.is_file():
            return FileResponse(candidate)
        index_file = dist / "index.html"
        if index_file.exists():
            return FileResponse(index_file)
        raise HTTPException(status_code=404, detail="Not found.")

    return app


app = create_app()
