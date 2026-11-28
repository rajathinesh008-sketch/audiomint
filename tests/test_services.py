"""Unit tests for the audio, risk, context, speech, and storage services."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import numpy as np

from backend.config import Settings
from backend.db import Database, dump_json, load_json
from backend.services import audio, context, risk, separation, speech


def test_wav_roundtrip_and_metadata(tmp_path: Path):
    samples = (0.25 * np.sin(2 * np.pi * 440 * np.arange(16_000) / 16_000)).astype(np.float32)
    path = audio.write_wav(tmp_path / "tone.wav", samples, 16_000)

    loaded, rate = audio.read_audio(path)
    assert rate == 16_000
    assert loaded.shape == samples.shape
    assert np.max(np.abs(loaded - samples)) < 1e-3

    metadata = audio.probe_metadata(path)
    assert metadata["sample_rate"] == 16_000
    assert metadata["channels"] == 1
    assert abs(metadata["duration_seconds"] - 1.0) < 0.01


def test_resampling_preserves_duration():
    samples = np.ones(44_100, dtype=np.float32)
    resampled = audio.resample_audio(samples, 44_100, 16_000)
    assert resampled.size == 16_000
    assert resampled.dtype == np.float32


def test_feature_extraction_on_a_pure_tone():
    sample_rate = 16_000
    samples = (0.4 * np.sin(2 * np.pi * 1000 * np.arange(sample_rate) / sample_rate)).astype(
        np.float32
    )
    features = audio.extract_features(samples, sample_rate)

    assert features["engine"] == "numpy-dsp"
    assert features["sample_rate"] == 16_000
    assert 0.38 <= features["peak"] <= 0.42
    assert 950 <= features["spectral_centroid_hz"] <= 1100
    assert features["duration_seconds"] == 1.0
    bands = features["frequency_bands"]
    assert abs(sum(bands.values()) - 1.0) < 0.01
    assert bands["mid_ratio"] > 0.9
    assert features["frame_count"] > 0
    assert len(features["energy_profile"]) >= 4


def test_waveform_envelope_shape_and_mfcc():
    samples = (0.2 * np.sin(2 * np.pi * 220 * np.arange(8_000) / 16_000)).astype(np.float32)
    envelope = audio.waveform_envelope(samples, buckets=64)
    assert len(envelope) == 64
    assert all(point["min"] <= point["max"] for point in envelope)
    assert any(point["rms"] > 0 for point in envelope)

    coefficients = audio.mfcc(samples, 16_000)
    assert coefficients.ndim == 2
    assert coefficients.shape[1] == 13
    assert coefficients.shape[0] > 0


def test_band_filters_change_the_spectrum():
    sample_rate = 16_000
    samples = (
        0.3 * np.sin(2 * np.pi * 200 * np.arange(sample_rate) / sample_rate)
        + 0.3 * np.sin(2 * np.pi * 3000 * np.arange(sample_rate) / sample_rate)
    ).astype(np.float32)

    low = audio.lowpass(samples, sample_rate, 500)
    high = audio.highpass(samples, sample_rate, 2000)
    low_features = audio.extract_features(low, sample_rate)
    high_features = audio.extract_features(high, sample_rate)

    assert low_features["spectral_centroid_hz"] < 800
    assert high_features["spectral_centroid_hz"] > 2000


def test_risk_severity_bands():
    assert risk.severity_for(0) == "PEACEFUL"
    assert risk.severity_for(20) == "PEACEFUL"
    assert risk.severity_for(21) == "INFO"
    assert risk.severity_for(40) == "INFO"
    assert risk.severity_for(41) == "WARNING"
    assert risk.severity_for(70) == "WARNING"
    assert risk.severity_for(71) == "CRITICAL"
    assert risk.severity_for(100) == "CRITICAL"


def _risk_inputs(*, music: bool = False, context_level: str = "none"):
    acoustic = {
        "rms": 0.2,
        "peak": 0.9,
        "spectral_centroid_hz": 2500,
        "harmonic_ratio": 0.2,
        "silence_ratio": 0.05,
    }
    sound_events = {
        "top_labels": [
            {"label": "gunshot", "category": "emergency", "score": 0.95},
            {"label": "scream", "category": "emergency", "score": 0.9},
            {"label": "glass_breaking", "category": "emergency", "score": 0.9},
        ],
        "events": [],
    }
    music_result = {"is_music": music}
    context_result = {
        "emergency_assessment": {"level": context_level, "explanation": "Multiple cues."}
    }
    return acoustic, sound_events, music_result, context_result


def test_risk_assessment_combines_evidence():
    acoustic, sound_events, music_result, context_result = _risk_inputs(context_level="high")
    result = risk.assess(
        acoustic, "", {"count": 2}, sound_events, music_result, context_result
    )

    assert result["score"] >= 71
    assert result["severity"] == "CRITICAL"
    assert result["category"] == "Police"
    assert result["signal_scores"]["sound_events"] > 40
    assert result["signal_scores"]["acoustic"] > 0
    assert result["signal_scores"]["context"] == 22
    assert result["should_notify"] is True
    assert "not a certified emergency determination" in result["reasoning"]
    assert "professional emergency services" in result["recommended_response"]


def test_music_mitigates_the_score():
    acoustic, sound_events, _, context_result = _risk_inputs()
    without_music = risk.assess(acoustic, "", {"count": 0}, sound_events, {"is_music": False}, context_result)
    with_music = risk.assess(acoustic, "", {"count": 0}, sound_events, {"is_music": True}, context_result)

    assert with_music["score"] < without_music["score"]
    assert any(
        factor["signal"] == "music_mitigation" for factor in with_music["risk_factors"]
    )


def test_distress_language_raises_the_score_and_category():
    result = risk.assess(
        {},
        "Please help me, call an ambulance, he cannot breathe.",
        {"count": 0},
        {"top_labels": [], "events": []},
        {"is_music": False},
        {"emergency_assessment": {"level": "none"}},
    )
    # Transcript-only evidence is deliberately capped at 40/100 (INFO); a
    # warning requires corroborating sound or acoustic evidence.
    assert result["score"] == 40
    assert result["severity"] == "INFO"
    assert result["category"] == "General"
    assert any(factor["signal"] == "transcript" for factor in result["risk_factors"])


def test_transcript_and_sound_evidence_assigns_medical_category():
    result = risk.assess(
        {},
        "Please help me, call an ambulance, he cannot breathe.",
        {"count": 0},
        {
            "top_labels": [
                {"label": "gunshot", "category": "emergency", "score": 0.95}
            ],
            "events": [],
        },
        {"is_music": False},
        {"emergency_assessment": {"level": "none"}},
    )
    assert result["score"] >= 41
    assert result["severity"] in {"WARNING", "CRITICAL"}
    assert result["category"] == "Medical"


def test_notification_threshold_respects_user_setting():
    acoustic, sound_events, music_result, context_result = _risk_inputs()
    warning = risk.assess(acoustic, "", {"count": 0}, sound_events, music_result, context_result, "INFO")
    assert warning["severity"] == "WARNING"
    assert warning["should_notify"] is True

    _, _, _, critical_context = _risk_inputs(context_level="high")
    critical_only = risk.assess(
        acoustic, "", {"count": 0}, sound_events, music_result, critical_context, "CRITICAL"
    )
    assert critical_only["severity"] == "CRITICAL"
    assert critical_only["should_notify"] is True

    never = risk.assess(
        acoustic, "", {"count": 0}, sound_events, music_result, context_result, "NEVER"
    )
    assert never["should_notify"] is False
    assert never["notify_threshold"] == "NEVER"


def test_empty_risk_inputs_are_peaceful():
    result = risk.assess(
        {},
        "",
        {"count": 0},
        {"top_labels": [], "events": []},
        {"is_music": False},
        {"emergency_assessment": {"level": "none"}},
    )
    assert result["score"] == 0
    assert result["severity"] == "PEACEFUL"
    assert result["category"] == "General"
    assert result["should_notify"] is False


def test_context_fallback_flags_emergency_labels(settings: Settings):
    result = context.analyze(
        "",
        {"count": 0, "segments": []},
        {
            "top_labels": [
                {"label": "siren", "category": "emergency", "score": 0.9},
                {"label": "gunshot", "category": "emergency", "score": 0.8},
            ],
            "events": [],
        },
        {"is_music": False},
        {"duration_seconds": 8.0},
        {"stems": []},
        settings,
    )
    assert result["engine"] == "heuristic-context"
    assert result["emergency_assessment"]["level"] == "high"
    assert "siren" in result["sound_interpretation"]
    assert result["warnings"] == []


def test_context_falls_back_when_gemini_returns_nothing(settings: Settings, monkeypatch):
    settings.ai_mode = "auto"
    settings.gemini_api_key = "test-key"
    monkeypatch.setattr(context, "_gemini", lambda prompt, config: None)

    result = context.analyze(
        "help me",
        {"count": 1, "segments": []},
        {"top_labels": [{"label": "speech", "category": "human", "score": 0.7}], "events": []},
        {"is_music": False},
        {"duration_seconds": 2.0},
        {"stems": []},
        settings,
    )
    assert result["engine"] == "heuristic-context"
    assert any("did not return a usable response" in warning for warning in result["warnings"])


def test_context_warns_when_gemini_is_not_configured(settings: Settings):
    settings.ai_mode = "auto"
    settings.gemini_api_key = ""
    result = context.analyze(
        "", {"count": 0}, {"top_labels": [], "events": []}, {"is_music": False}, {}, {}, settings
    )
    assert any("GEMINI_API_KEY is not configured" in warning for warning in result["warnings"])


def test_speech_cleaning_removes_hallucinations_and_duplicates():
    text, segments = speech.clean_transcript(
        "Thanks for watching",
        [
            {"start": 0, "end": 1, "text": "Thanks for watching"},
            {"start": 1, "end": 2, "text": "help me"},
            {"start": 2, "end": 3, "text": "help me"},
            {"start": 3, "end": 4, "text": "   "},
        ],
    )
    assert text == "help me"
    assert len(segments) == 1
    assert segments[0]["start"] == 1


def test_speech_heuristic_mode_is_honest(settings: Settings):
    result = speech.transcribe("does-not-exist.wav", settings)
    assert result["text"] == ""
    assert result["segments"] == []
    assert result["engine"] == "unavailable"
    assert any("heuristic mode" in warning for warning in result["warnings"])


def test_speech_real_mode_reports_missing_engines(settings: Settings):
    settings.ai_mode = "real"
    settings.assemblyai_api_key = ""
    result = speech.transcribe("does-not-exist.wav", settings)
    assert result["text"] == ""
    assert result["engine"] == "unavailable"
    assert any("No speech-recognition engine was available" in warning for warning in result["warnings"])


def test_source_separation_creates_four_and_two_stems(tmp_path: Path, settings: Settings):
    settings.ensure_directories()
    sample_rate = 16_000
    samples = (
        0.2 * np.sin(2 * np.pi * 200 * np.arange(sample_rate * 2) / sample_rate)
        + 0.1 * np.sin(2 * np.pi * 3000 * np.arange(sample_rate * 2) / sample_rate)
    ).astype(np.float32)
    source = audio.write_wav(tmp_path / "mix.wav", samples, sample_rate)

    four = separation.separate(1, str(source), samples, sample_rate, settings, settings.separated_dir)
    assert four["mode"] == "4stem"
    assert four["engine"] == "dsp-filter-fallback"
    assert len(four["stems"]) == 4
    for stem in four["stems"]:
        assert Path(stem["path"]).exists()
        assert stem["size_bytes"] > 0

    two = separation.separate(
        2, str(source), samples, sample_rate, settings, settings.separated_dir, mode="2stem"
    )
    assert two["mode"] == "2stem"
    assert {stem["name"] for stem in two["stems"]} == {"vocals", "accompaniment"}


def test_database_initializes_seven_tables(tmp_path: Path):
    path = tmp_path / "db.sqlite"
    db = Database(path)

    import asyncio

    asyncio.run(db.initialize())
    asyncio.run(db.initialize())  # migrations must be idempotent

    with sqlite3.connect(path) as connection:
        tables = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'"
            )
        }
    assert tables == {
        "users",
        "sessions",
        "audio_records",
        "jobs",
        "analysis_results",
        "emergency_events",
        "user_settings",
    }


def test_json_helpers_are_defensive():
    assert load_json(None, []) == []
    assert load_json("not-json", {"fallback": True}) == {"fallback": True}
    assert load_json('{"a": 1}', {}) == {"a": 1}
    assert dump_json({"a": 1}) == '{"a":1}'
