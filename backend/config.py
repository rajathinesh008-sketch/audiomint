"""Runtime configuration for the AudioMind backend.

Values are read from environment variables so that credentials never live in
source code.  The defaults are deliberately safe: notifications start in
simulation mode and optional AI models fall back to deterministic local
analysis when their heavy dependencies or credentials are unavailable.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path


def _env_bool(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _env_int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, str(default)))
    except (TypeError, ValueError):
        return default


def _env_list(name: str, default: list[str]) -> list[str]:
    raw = os.getenv(name)
    if not raw:
        return list(default)
    return [item.strip() for item in raw.split(",") if item.strip()]


@dataclass(slots=True)
class Settings:
    """Application settings.

    The object is intentionally plain so that tests can construct an isolated
    instance without mutating process-wide environment variables.
    """

    base_dir: Path = field(default_factory=lambda: Path(__file__).resolve().parent.parent)
    database_path: Path | None = None
    upload_dir: Path | None = None
    separated_dir: Path | None = None
    frontend_dist: Path | None = None

    app_name: str = "AudioMind"
    environment: str = "development"
    demo_mode: bool = False

    session_ttl_seconds: int = 24 * 60 * 60
    max_upload_bytes: int = 100 * 1024 * 1024
    max_analysis_seconds: int = 300
    allowed_extensions: tuple[str, ...] = (
        ".wav",
        ".mp3",
        ".m4a",
        ".aac",
        ".ogg",
        ".oga",
        ".flac",
        ".webm",
        ".mp4",
    )

    ai_mode: str = "auto"  # auto | heuristic | real
    whisper_model: str = "base"
    ast_model: str = "MIT/ast-finetuned-audioset-10-10-0.4593"
    demucs_model: str = "htdemucs"
    gemini_model: str = "gemini-2.0-flash"
    gemini_api_key: str = ""
    assemblyai_api_key: str = ""

    notification_mode: str = "simulation"  # simulation | live
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_from: str = ""
    smtp_use_tls: bool = True

    twilio_account_sid: str = ""
    twilio_auth_token: str = ""
    twilio_from_number: str = ""
    twilio_voice_from: str = ""

    cors_origins: list[str] = field(
        default_factory=lambda: [
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "http://localhost:8000",
            "http://127.0.0.1:8000",
        ]
    )

    otp_debug: bool = False
    log_level: str = "INFO"

    def __post_init__(self) -> None:
        base = Path(self.base_dir)
        if self.database_path is None:
            self.database_path = base / "audio_intelligence.db"
        if self.upload_dir is None:
            self.upload_dir = base / "uploads"
        if self.separated_dir is None:
            self.separated_dir = base / "separated"
        if self.frontend_dist is None:
            self.frontend_dist = base / "frontend" / "dist"
        self.database_path = Path(self.database_path)
        self.upload_dir = Path(self.upload_dir)
        self.separated_dir = Path(self.separated_dir)
        self.frontend_dist = Path(self.frontend_dist)

    @classmethod
    def from_env(cls, base_dir: str | Path | None = None) -> "Settings":
        base = Path(base_dir) if base_dir else Path(__file__).resolve().parent.parent
        return cls(
            base_dir=base,
            database_path=Path(os.getenv("AUDIOMIND_DB", base / "audio_intelligence.db")),
            upload_dir=Path(os.getenv("AUDIOMIND_UPLOAD_DIR", base / "uploads")),
            separated_dir=Path(os.getenv("AUDIOMIND_SEPARATED_DIR", base / "separated")),
            frontend_dist=Path(os.getenv("AUDIOMIND_FRONTEND_DIST", base / "frontend" / "dist")),
            environment=os.getenv("AUDIOMIND_ENV", "development"),
            demo_mode=_env_bool("AUDIOMIND_DEMO", False),
            session_ttl_seconds=_env_int("AUDIOMIND_SESSION_TTL", 24 * 60 * 60),
            max_upload_bytes=_env_int("AUDIOMIND_MAX_UPLOAD_BYTES", 100 * 1024 * 1024),
            max_analysis_seconds=_env_int("AUDIOMIND_MAX_ANALYSIS_SECONDS", 300),
            ai_mode=os.getenv("AUDIOMIND_AI_MODE", "auto").strip().lower(),
            whisper_model=os.getenv("AUDIOMIND_WHISPER_MODEL", "base"),
            ast_model=os.getenv(
                "AUDIOMIND_AST_MODEL", "MIT/ast-finetuned-audioset-10-10-0.4593"
            ),
            demucs_model=os.getenv("AUDIOMIND_DEMUCS_MODEL", "htdemucs"),
            gemini_model=os.getenv("AUDIOMIND_GEMINI_MODEL", "gemini-2.0-flash"),
            gemini_api_key=os.getenv("GEMINI_API_KEY", ""),
            assemblyai_api_key=os.getenv("ASSEMBLYAI_API_KEY", ""),
            notification_mode=os.getenv("AUDIOMIND_NOTIFICATION_MODE", "simulation").strip().lower(),
            smtp_host=os.getenv("SMTP_HOST", "smtp.gmail.com"),
            smtp_port=_env_int("SMTP_PORT", 587),
            smtp_username=os.getenv("SMTP_USERNAME", ""),
            smtp_password=os.getenv("SMTP_PASSWORD", ""),
            smtp_from=os.getenv("SMTP_FROM", ""),
            smtp_use_tls=_env_bool("SMTP_USE_TLS", True),
            twilio_account_sid=os.getenv("TWILIO_ACCOUNT_SID", ""),
            twilio_auth_token=os.getenv("TWILIO_AUTH_TOKEN", ""),
            twilio_from_number=os.getenv("TWILIO_FROM_NUMBER", ""),
            twilio_voice_from=os.getenv("TWILIO_VOICE_FROM", ""),
            cors_origins=_env_list(
                "AUDIOMIND_CORS_ORIGINS",
                [
                    "http://localhost:5173",
                    "http://127.0.0.1:5173",
                    "http://localhost:8000",
                    "http://127.0.0.1:8000",
                ],
            ),
            otp_debug=_env_bool("AUDIOMIND_OTP_DEBUG", False),
            log_level=os.getenv("AUDIOMIND_LOG_LEVEL", "INFO"),
        )

    def ensure_directories(self) -> None:
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self.upload_dir.mkdir(parents=True, exist_ok=True)
        self.separated_dir.mkdir(parents=True, exist_ok=True)

    @property
    def normalized_dir(self) -> Path:
        return self.upload_dir / "normalized"

    @property
    def live_notifications_enabled(self) -> bool:
        return bool(self.smtp_username and self.smtp_password)

    @property
    def twilio_enabled(self) -> bool:
        return bool(self.twilio_account_sid and self.twilio_auth_token)

    @property
    def gemini_enabled(self) -> bool:
        return bool(self.gemini_api_key)
