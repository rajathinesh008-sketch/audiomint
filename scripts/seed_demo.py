"""Seed a reproducible AudioMind demonstration workspace.

The script creates a demo account and runs the real nine-stage pipeline on
three synthetic recordings.  The audio is generated locally (siren/alarm,
quiet room tone, and a tonal chord progression), so no external model weights
or credentials are required.  Every result is genuine pipeline output; the
speech transcript is empty because no ASR engine is installed.

Usage:
    python scripts/seed_demo.py [--force]

Credentials:
    demo / Demo1234
"""

from __future__ import annotations

import argparse
import asyncio
import sys
import time
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.config import Settings  # noqa: E402
from backend.db import Database  # noqa: E402
from backend.security import hash_password  # noqa: E402
from backend.services import audio as audio_service  # noqa: E402
from backend.services.pipeline import Pipeline  # noqa: E402

DEMO_USERNAME = "demo"
DEMO_EMAIL = "demo@audiomind.local"
DEMO_PASSWORD = "Demo1234"
DEMO_TITLE_PREFIX = "Demo — "


def _write_pcm(path: Path, samples: np.ndarray, sample_rate: int = 16_000) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    pcm = (np.clip(samples, -1.0, 1.0) * 32767.0).astype("<i2")
    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(sample_rate)
        handle.writeframes(pcm.tobytes())
    return path


def siren_sequence(seconds: float = 8.0, sample_rate: int = 16_000) -> np.ndarray:
    """Siren, alarm beeps, a noisy scream-like burst, and a transient crash."""

    time_axis = np.arange(int(seconds * sample_rate)) / sample_rate
    signal = np.zeros_like(time_axis)

    siren = time_axis < 2.5
    signal[siren] = 0.55 * np.sin(2 * np.pi * 900 * time_axis[siren]) * (
        0.55 + 0.45 * np.sin(2 * np.pi * 1.2 * time_axis[siren])
    )

    alarm = (time_axis >= 2.5) & (time_axis < 4.5)
    gate = (np.sin(2 * np.pi * 2.0 * time_axis[alarm]) > 0).astype(float)
    signal[alarm] = 0.5 * np.sin(2 * np.pi * 1200 * time_axis[alarm]) * gate

    rng = np.random.default_rng(4)
    scream = (time_axis >= 4.5) & (time_axis < 6.5)
    signal[scream] = 0.5 * rng.normal(0, 0.35, scream.sum()) + 0.25 * np.sin(
        2 * np.pi * 2200 * time_axis[scream]
    )

    crash_start = int(6.5 * sample_rate)
    signal[crash_start : crash_start + 800] += rng.normal(0, 0.9, 800)
    return signal


def quiet_room(seconds: float = 5.0, sample_rate: int = 16_000) -> np.ndarray:
    rng = np.random.default_rng(11)
    return 0.008 * rng.normal(0, 1, int(seconds * sample_rate))


def chord_progression(seconds: float = 7.0, sample_rate: int = 16_000) -> np.ndarray:
    time_axis = np.arange(int(seconds * sample_rate)) / sample_rate
    signal = np.zeros_like(time_axis)
    chords = [
        (261.63, 329.63, 392.00),  # C major
        (220.00, 261.63, 329.63),  # A minor
        (174.61, 220.00, 261.63),  # F major
        (196.00, 246.94, 293.66),  # G major
    ]
    length = seconds / len(chords)
    for index, chord in enumerate(chords):
        start = int(index * length * sample_rate)
        end = int((index + 1) * length * sample_rate)
        local = time_axis[start:end]
        envelope = np.minimum(1.0, np.minimum(local * 8, (length - local) * 8))
        for frequency in chord:
            signal[start:end] += 0.09 * np.sin(2 * np.pi * frequency * local) * envelope
    return signal


def build_demo_audio(directory: Path) -> list[dict]:
    directory.mkdir(parents=True, exist_ok=True)
    tracks = [
        {
            "filename": "demo_siren_alarm.wav",
            "title": f"{DEMO_TITLE_PREFIX}synthetic siren and alarm sequence",
            "source": "upload",
            "samples": siren_sequence(),
        },
        {
            "filename": "demo_quiet_room.wav",
            "title": f"{DEMO_TITLE_PREFIX}quiet room tone",
            "source": "upload",
            "samples": quiet_room(),
        },
        {
            "filename": "demo_chord_progression.wav",
            "title": f"{DEMO_TITLE_PREFIX}tonal chord progression",
            "source": "upload",
            "samples": chord_progression(),
        },
    ]
    for track in tracks:
        path = directory / track["filename"]
        _write_pcm(path, track["samples"])
        track["path"] = path
    return tracks


async def ensure_demo_user(db: Database) -> tuple[int, bool]:
    existing = await db.fetchone(
        "SELECT id FROM users WHERE username = ? OR email = ?", (DEMO_USERNAME, DEMO_EMAIL)
    )
    now = time.time()
    if existing:
        await db.execute(
            "UPDATE users SET email = ?, full_name = ?, updated_at = ? WHERE id = ?",
            (DEMO_EMAIL, "Demo Analyst", now, existing["id"]),
        )
        return int(existing["id"]), False

    salt, digest = hash_password(DEMO_PASSWORD)
    user_id = await db.execute(
        """
        INSERT INTO users (username, email, password_hash, password_salt, full_name,
            phone, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            DEMO_USERNAME,
            DEMO_EMAIL,
            digest,
            salt,
            "Demo Analyst",
            "",
            now,
            now,
        ),
    )
    await db.execute(
        """
        INSERT INTO user_settings (user_id, notification_mode, email_enabled, sms_enabled,
            voice_enabled, email_recipient, sms_recipient, voice_recipient,
            auto_notify_severity, theme, created_at, updated_at)
        VALUES (?, 'simulation', 1, 0, 0, ?, '', '', 'WARNING', 'dark', ?, ?)
        """,
        (user_id, DEMO_EMAIL, now, now),
    )
    return int(user_id), True


async def clear_demo_jobs(db: Database, user_id: int) -> int:
    rows = await db.fetchall(
        "SELECT id FROM jobs WHERE user_id = ?", (user_id,)
    )
    removed = 0
    for row in rows:
        await db.execute("DELETE FROM jobs WHERE id = ?", (row["id"],))
        removed += 1
    return removed


async def create_job(db: Database, user_id: int, track: dict, settings: Settings) -> int:
    metadata = audio_service.probe_metadata(track["path"])
    now = time.time()
    audio_id = await db.execute(
        """
        INSERT INTO audio_records (user_id, filename, stored_name, stored_path, source,
            mime_type, size_bytes, duration_seconds, title, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            user_id,
            track["filename"],
            track["filename"],
            str(track["path"]),
            track["source"],
            "audio/wav",
            track["path"].stat().st_size,
            metadata["duration_seconds"],
            track["title"],
            now,
        ),
    )
    return int(
        await db.execute(
            """
            INSERT INTO jobs (audio_id, user_id, status, stage, progress, created_at)
            VALUES (?, ?, 'queued', 'queued', 0, ?)
            """,
            (audio_id, user_id, now),
        )
    )


async def main(force: bool) -> int:
    settings = Settings.from_env(ROOT)
    settings.ai_mode = "heuristic"
    settings.demo_mode = True
    settings.notification_mode = "simulation"
    settings.ensure_directories()
    db = Database(settings.database_path)
    await db.initialize()

    user_id, created = await ensure_demo_user(db)
    if force:
        removed = await clear_demo_jobs(db, user_id)
        print(f"Removed {removed} existing demo job(s).")

    existing = await db.fetchone(
        "SELECT j.id AS job_id, a.title FROM jobs j JOIN audio_records a ON a.id = j.audio_id "
        "WHERE j.user_id = ? AND a.title LIKE ? LIMIT 1",
        (user_id, f"{DEMO_TITLE_PREFIX}%"),
    )
    if existing and not force:
        print(f"Demo workspace already seeded (job #{existing['job_id']}). Use --force to rebuild.")
        print(f"Sign in as {DEMO_USERNAME} / {DEMO_PASSWORD}.")
        return 0

    tracks = build_demo_audio(settings.upload_dir / "demo")
    pipeline = Pipeline(settings, db)
    job_ids = []
    for track in tracks:
        job_id = await create_job(db, user_id, track, settings)
        print(f"Running pipeline for {track['title']} (job #{job_id})…")
        await pipeline.run(job_id)
        job_ids.append(job_id)

    print("\nSeeded demo analyses:")
    for job_id in job_ids:
        row = await db.fetchone(
            """
            SELECT j.id, j.status, j.progress, a.title, e.risk_score, e.severity,
                   e.category, e.notification_status, e.notification_mode
            FROM jobs j
            JOIN audio_records a ON a.id = j.audio_id
            LEFT JOIN emergency_events e ON e.job_id = j.id
            WHERE j.id = ?
            """,
            (job_id,),
        )
        if row:
            print(
                f"  job #{row['id']}: {row['status']} · {row['title']} · "
                f"{row['severity']} {row['risk_score']}/100 · "
                f"{row['category']} · {row['notification_status']} ({row['notification_mode']})"
            )
    print(
        f"\nAccount: {DEMO_USERNAME} / {DEMO_PASSWORD}\n"
        f"Database: {settings.database_path}\n"
        "Demo mode is enabled, so password-reset codes are shown in development."
    )
    if created:
        print("Created the demo account.")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Seed the AudioMind demo workspace.")
    parser.add_argument("--force", action="store_true", help="Remove and rebuild demo jobs.")
    args = parser.parse_args()
    raise SystemExit(asyncio.run(main(args.force)))
