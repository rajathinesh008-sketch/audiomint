"""Shared fixtures for the AudioMind test suite.

Every test gets an isolated application instance, SQLite database, upload
directory, and separated-stem directory under a temporary folder.  The AI mode
is forced to ``heuristic`` so tests never download model weights or call an
external provider.
"""

from __future__ import annotations

import io
import wave
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient

from backend.config import Settings
from backend.main import create_app


def wav_bytes(samples: np.ndarray, sample_rate: int = 16_000) -> bytes:
    """Encode mono float samples as a 16-bit PCM WAV byte string."""

    pcm = (np.clip(np.asarray(samples, dtype=np.float32), -1.0, 1.0) * 32767.0).astype("<i2")
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(sample_rate)
        handle.writeframes(pcm.tobytes())
    return buffer.getvalue()


def siren_sequence(seconds: float = 8.0, sample_rate: int = 16_000) -> np.ndarray:
    """Deterministic siren/alarm/scream/crash sequence used by the demo seeder."""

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


def tone(frequency: float = 440.0, seconds: float = 2.0, sample_rate: int = 16_000) -> np.ndarray:
    time_axis = np.arange(int(seconds * sample_rate)) / sample_rate
    return 0.3 * np.sin(2 * np.pi * frequency * time_axis)


@pytest.fixture()
def settings(tmp_path: Path) -> Settings:
    return Settings(
        base_dir=tmp_path,
        database_path=tmp_path / "test.db",
        upload_dir=tmp_path / "uploads",
        separated_dir=tmp_path / "separated",
        frontend_dist=tmp_path / "dist",
        demo_mode=True,
        ai_mode="heuristic",
        notification_mode="simulation",
        otp_debug=True,
    )


@pytest.fixture()
def client(settings: Settings):
    app = create_app(settings)
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def account(client: TestClient):
    """Register a unique account and return (headers, payload)."""

    payload = {
        "username": "analyst",
        "email": "analyst@example.com",
        "password": "StrongPass9",
        "full_name": "Test Analyst",
    }
    response = client.post("/api/auth/register", json=payload)
    assert response.status_code == 201, response.text
    body = response.json()
    headers = {"Authorization": f"Bearer {body['token']}"}
    return headers, body


@pytest.fixture()
def second_account(client: TestClient):
    payload = {
        "username": "observer",
        "email": "observer@example.com",
        "password": "StrongPass9",
        "full_name": "Second Analyst",
    }
    response = client.post("/api/auth/register", json=payload)
    assert response.status_code == 201, response.text
    body = response.json()
    return {"Authorization": f"Bearer {body['token']}"}, body


@pytest.fixture()
def completed_job(client: TestClient, account):
    """Upload the synthetic siren recording and wait for the pipeline."""

    headers, _ = account
    response = client.post(
        "/api/audio/upload",
        files={"file": ("siren.wav", wav_bytes(siren_sequence()), "audio/wav")},
        data={"title": "Pytest siren sequence"},
        headers=headers,
    )
    assert response.status_code == 201, response.text
    job_id = response.json()["job"]["id"]

    import time

    deadline = time.time() + 60
    while time.time() < deadline:
        job = client.get(f"/api/jobs/{job_id}", headers=headers).json()["job"]
        if job["status"] in {"completed", "failed"}:
            assert job["status"] == "completed", job
            return job_id
        time.sleep(0.2)
    raise AssertionError("The analysis pipeline did not finish within 60 seconds.")
