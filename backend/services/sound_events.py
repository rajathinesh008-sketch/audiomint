"""Sound event detection.

When the Audio Spectrogram Transformer and PyTorch are installed the module
uses them.  Otherwise it applies an explainable DSP heuristic over two-second
windows.  The result always records which engine produced the labels.
"""

from __future__ import annotations

from typing import Any

import numpy as np

from ..config import Settings
from .audio import extract_features

WINDOW_SECONDS = 2.0
HOP_SECONDS = 1.0

CATEGORY_MAP = {
    "alarm": "emergency",
    "siren": "emergency",
    "scream": "emergency",
    "shout": "human",
    "gunshot": "emergency",
    "glass_breaking": "emergency",
    "crash": "emergency",
    "explosion": "emergency",
    "fire": "emergency",
    "smoke_alarm": "emergency",
    "speech": "human",
    "dog_bark": "human",
    "baby_cry": "human",
    "crowd": "human",
    "music": "music",
    "singing": "music",
    "wind": "nature",
    "rain": "nature",
    "water": "nature",
    "vehicle": "vehicle",
    "traffic": "vehicle",
    "silence": "ambient",
}

EMERGENCY_WEIGHTS = {
    "gunshot": 30,
    "explosion": 30,
    "scream": 20,
    "glass_breaking": 16,
    "crash": 15,
    "fire": 20,
    "smoke_alarm": 18,
    "siren": 14,
    "alarm": 12,
    "shout": 8,
}

AUDIOSET_NAMES = {
    "alarm": "Alarm",
    "siren": "Siren",
    "scream": "Scream",
    "shout": "Shout",
    "gunshot": "Gunshot, gunfire",
    "glass_breaking": "Glass",
    "crash": "Crash",
    "explosion": "Explosion",
    "fire": "Fire",
    "smoke_alarm": "Smoke detector, smoke alarm",
    "speech": "Speech",
    "dog_bark": "Dog",
    "baby_cry": "Baby cry, infant cry",
    "crowd": "Crowd",
    "music": "Music",
    "singing": "Singing",
    "wind": "Wind",
    "rain": "Rain",
    "water": "Water",
    "vehicle": "Vehicle",
    "traffic": "Traffic noise, roadway noise",
    "silence": "Silence",
}


def _modulation_strength(samples: np.ndarray, sample_rate: int) -> tuple[float, float]:
    """Return (modulation rate Hz, strength) from the amplitude envelope."""

    frame = max(64, int(sample_rate * 0.02))
    count = samples.size // frame
    if count < 8:
        return 0.0, 0.0
    envelope = np.sqrt(np.mean(samples[: count * frame].reshape(count, frame) ** 2, axis=1) + 1e-12)
    envelope -= np.mean(envelope)
    if float(np.max(np.abs(envelope))) < 1e-6:
        return 0.0, 0.0
    spectrum = np.abs(np.fft.rfft(envelope))
    frequencies = np.fft.rfftfreq(envelope.size, d=frame / sample_rate)
    region = (frequencies >= 0.5) & (frequencies <= 8.0)
    if not np.any(region):
        return 0.0, 0.0
    index = int(np.argmax(spectrum[region]))
    rate = float(frequencies[region][index])
    strength = float(spectrum[region][index] / (np.sum(spectrum[region]) + 1e-9))
    return rate, strength


def _heuristic_window(samples: np.ndarray, sample_rate: int) -> list[dict[str, Any]]:
    features = extract_features(samples, sample_rate)
    rms = features["rms"]
    peak = features["peak"]
    centroid = features["spectral_centroid_hz"]
    flatness = features["spectral_flatness"]
    harmonic = features["harmonic_ratio"]
    crest = features["crest_factor"]
    low = features["frequency_bands"]["low_ratio"]
    high = features["frequency_bands"]["high_ratio"]
    zcr = features["zero_crossing_rate"]
    modulation_rate, modulation_strength = _modulation_strength(samples, sample_rate)

    scores: dict[str, float] = {}

    if rms < 0.004:
        return [
            {
                "label": "silence",
                "name": AUDIOSET_NAMES["silence"],
                "category": "ambient",
                "score": 0.55,
            }
        ]

    # Alarm and siren: tonal content in the mid band with periodic modulation.
    tonal = max(0.0, harmonic)
    mid_tone = 1.0 if 500 <= centroid <= 2500 else 0.45
    scores["alarm"] = min(1.0, 0.28 + 0.45 * tonal + 0.35 * modulation_strength) * mid_tone
    scores["siren"] = min(1.0, 0.18 + 0.50 * tonal + 0.55 * modulation_strength) * (
        1.0 if 600 <= centroid <= 3000 else 0.4
    )

    # Scream: loud, bright, noisy, with a raised spectral centre.
    scores["scream"] = min(
        1.0,
        0.15
        + 0.35 * min(1.0, rms / 0.12)
        + 0.30 * min(1.0, max(0.0, (centroid - 1800) / 2500))
        + 0.25 * min(1.0, flatness / 0.35),
    )
    scores["shout"] = min(
        1.0,
        0.10
        + 0.30 * min(1.0, rms / 0.10)
        + 0.25 * min(1.0, max(0.0, (centroid - 900) / 1800))
        + 0.20 * min(1.0, modulation_strength * 2),
    )

    # Transient emergency sounds.
    scores["gunshot"] = min(
        1.0,
        0.10 + 0.45 * min(1.0, peak / 0.8) + 0.30 * min(1.0, crest / 10) + 0.20 * min(1.0, high / 0.5),
    )
    scores["glass_breaking"] = min(
        1.0,
        0.08
        + 0.35 * min(1.0, high / 0.45)
        + 0.30 * min(1.0, flatness / 0.4)
        + 0.25 * min(1.0, crest / 8),
    )
    scores["crash"] = min(
        1.0,
        0.10 + 0.30 * min(1.0, rms / 0.12) + 0.25 * min(1.0, flatness / 0.4) + 0.20 * min(1.0, crest / 7),
    )
    scores["explosion"] = min(
        1.0,
        0.08 + 0.35 * min(1.0, peak / 0.9) + 0.25 * min(1.0, low / 0.5) + 0.25 * min(1.0, crest / 9),
    )

    # Music: harmonic, steady, and not dominated by high-frequency noise.
    scores["music"] = min(
        1.0,
        0.10
        + 0.45 * min(1.0, harmonic / 0.7)
        + 0.25 * min(1.0, features["tempo_strength"] / 0.4)
        + 0.20 * (1.0 - min(1.0, flatness / 0.4)),
    )
    scores["singing"] = min(
        1.0,
        0.05
        + 0.35 * min(1.0, harmonic / 0.65)
        + 0.25 * (1.0 if 150 <= features["estimated_f0_hz"] <= 900 else 0.0)
        + 0.20 * min(1.0, modulation_strength * 2),
    )

    # Human and environmental sounds.
    scores["speech"] = min(
        1.0,
        0.12
        + 0.30 * (1.0 if 250 <= centroid <= 2600 else 0.2)
        + 0.28 * min(1.0, modulation_strength * 2.5)
        + 0.20 * (1.0 - min(1.0, flatness / 0.5)),
    )
    scores["dog_bark"] = min(
        1.0,
        0.05
        + 0.25 * (1.0 if 400 <= centroid <= 1800 else 0.2)
        + 0.25 * min(1.0, crest / 8)
        + 0.20 * min(1.0, modulation_strength * 2),
    )
    scores["baby_cry"] = min(
        1.0,
        0.05
        + 0.30 * (1.0 if 800 <= centroid <= 3200 else 0.2)
        + 0.25 * min(1.0, harmonic / 0.6)
        + 0.20 * min(1.0, modulation_strength * 2),
    )
    scores["vehicle"] = min(1.0, 0.10 + 0.60 * min(1.0, low / 0.55) + 0.20 * min(1.0, rms / 0.1))
    scores["traffic"] = min(1.0, 0.08 + 0.50 * min(1.0, low / 0.5) + 0.25 * min(1.0, flatness / 0.3))
    scores["wind"] = min(1.0, 0.08 + 0.45 * min(1.0, flatness / 0.5) + 0.25 * (1.0 - min(1.0, rms / 0.05)))
    scores["rain"] = min(1.0, 0.08 + 0.40 * min(1.0, high / 0.5) + 0.20 * min(1.0, flatness / 0.4))
    scores["water"] = min(1.0, 0.06 + 0.35 * min(1.0, high / 0.45) + 0.20 * min(1.0, modulation_strength * 2))

    # Suppress implausible labels so every window does not return everything.
    if rms < 0.015:
        for label in ("gunshot", "explosion", "scream", "glass_breaking", "crash"):
            scores[label] *= 0.35
    if harmonic > 0.55 and flatness < 0.25:
        scores["scream"] *= 0.6
        scores["glass_breaking"] *= 0.6
    if flatness > 0.45:
        scores["music"] *= 0.45
        scores["singing"] *= 0.35

    ranked = sorted(scores.items(), key=lambda item: item[1], reverse=True)
    selected = [
        {
            "label": label,
            "name": AUDIOSET_NAMES.get(label, label.replace("_", " ").title()),
            "category": CATEGORY_MAP.get(label, "ambient"),
            "score": round(float(score), 3),
        }
        for label, score in ranked[:3]
        if score >= 0.38
    ]
    if not selected:
        selected = [
            {
                "label": "speech" if 200 <= centroid <= 3000 else "wind",
                "name": AUDIOSET_NAMES["speech"] if 200 <= centroid <= 3000 else AUDIOSET_NAMES["wind"],
                "category": "human" if 200 <= centroid <= 3000 else "nature",
                "score": 0.4,
            }
        ]
    return selected


def _classify_ast(path: str, settings: Settings, duration: float) -> dict[str, Any]:
    import torch  # type: ignore
    from transformers import AutoFeatureExtractor, AutoModelForAudioClassification  # type: ignore
    import soundfile as sf  # type: ignore

    model_name = settings.ast_model
    extractor = AutoFeatureExtractor.from_pretrained(model_name)
    model = AutoModelForAudioClassification.from_pretrained(model_name)
    model.eval()
    data, sample_rate = sf.read(path, dtype="float32", always_2d=True)
    mono = np.mean(data, axis=1)
    if sample_rate != 16_000:
        from .audio import resample_audio

        mono = resample_audio(mono, sample_rate, 16_000)
        sample_rate = 16_000

    labels = model.config.id2label
    events: list[dict[str, Any]] = []
    window = int(WINDOW_SECONDS * sample_rate)
    hop = int(HOP_SECONDS * sample_rate)
    starts = list(range(0, max(1, mono.size - window + 1), hop)) or [0]
    for start in starts:
        chunk = mono[start : start + window]
        if chunk.size < int(0.5 * sample_rate):
            continue
        inputs = extractor(chunk, sampling_rate=sample_rate, return_tensors="pt")
        with torch.no_grad():
            logits = model(**inputs).logits
            probabilities = torch.sigmoid(logits)[0]
        values, indices = torch.topk(probabilities, k=3)
        for value, index in zip(values.tolist(), indices.tolist()):
            name = labels.get(int(index), str(index))
            lowered = name.lower()
            label = "speech"
            for candidate in CATEGORY_MAP:
                if candidate.replace("_", " ") in lowered:
                    label = candidate
                    break
            if float(value) < 0.2:
                continue
            events.append(
                {
                    "label": label,
                    "name": name,
                    "category": CATEGORY_MAP.get(label, "ambient"),
                    "start": round(start / sample_rate, 2),
                    "end": round(min((start + window) / sample_rate, duration), 2),
                    "score": round(float(value), 3),
                    "source": "ast-sliding-window",
                }
            )
    return {
        "events": events,
        "engine": "ast",
        "window_seconds": WINDOW_SECONDS,
        "hop_seconds": HOP_SECONDS,
    }


def _merge_events(events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[str, list[dict[str, Any]]] = {}
    for event in events:
        grouped.setdefault(event["label"], []).append(event)
    merged: list[dict[str, Any]] = []
    for label, items in grouped.items():
        items.sort(key=lambda item: item["start"])
        current: dict[str, Any] | None = None
        for item in items:
            if current and item["start"] <= current["end"] + 0.6:
                current["end"] = max(current["end"], item["end"])
                current["score"] = max(current["score"], item["score"])
            else:
                if current:
                    merged.append(current)
                current = dict(item)
        if current:
            merged.append(current)
    merged.sort(key=lambda item: (item["start"], -item["score"]))
    return merged


def classify(path: str, settings: Settings, duration: float) -> dict[str, Any]:
    warnings: list[str] = []
    if settings.ai_mode in {"auto", "real"}:
        try:
            result = _classify_ast(path, settings, duration)
            events = _merge_events(result["events"])
            top: dict[str, dict[str, Any]] = {}
            for event in events:
                current = top.get(event["label"])
                if not current or event["score"] > current["score"]:
                    top[event["label"]] = {
                        "label": event["label"],
                        "name": event["name"],
                        "category": event["category"],
                        "score": event["score"],
                    }
            return {
                **result,
                "events": events,
                "top_labels": sorted(top.values(), key=lambda item: item["score"], reverse=True)[:8],
                "warnings": warnings,
            }
        except Exception as exc:  # noqa: BLE001
            warnings.append(
                "AST was unavailable, so the DSP sound-event heuristic was used. "
                f"Details: {type(exc).__name__}: {exc}"
            )

    from .audio import read_audio

    samples, sample_rate = read_audio(path, target_sample_rate=16_000)
    window = int(WINDOW_SECONDS * sample_rate)
    hop = int(HOP_SECONDS * sample_rate)
    starts = list(range(0, max(1, samples.size - window + 1), hop)) or [0]
    events: list[dict[str, Any]] = []
    for start in starts:
        chunk = samples[start : start + window]
        if chunk.size < int(0.4 * sample_rate):
            continue
        for item in _heuristic_window(chunk, sample_rate):
            events.append(
                {
                    **item,
                    "start": round(start / sample_rate, 2),
                    "end": round(min((start + window) / sample_rate, duration), 2),
                    "source": "dsp-sliding-window",
                }
            )
    merged = _merge_events(events)
    top: dict[str, dict[str, Any]] = {}
    for event in merged:
        current = top.get(event["label"])
        if not current or event["score"] > current["score"]:
            top[event["label"]] = {
                "label": event["label"],
                "name": event["name"],
                "category": event["category"],
                "score": event["score"],
            }
    return {
        "events": merged,
        "top_labels": sorted(top.values(), key=lambda item: item["score"], reverse=True)[:8],
        "engine": "heuristic-dsp",
        "window_seconds": WINDOW_SECONDS,
        "hop_seconds": HOP_SECONDS,
        "warnings": warnings,
    }
