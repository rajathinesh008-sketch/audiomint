"""Music and tonal analysis.

Librosa is used when installed; otherwise chroma, tempo, key, and genre
heuristics are computed with NumPy from the normalized audio.
"""

from __future__ import annotations

from typing import Any

import numpy as np

from ..config import Settings
from .audio import extract_features, frame_signal

PITCH_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
MAJOR_PROFILE = np.array(
    [6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88]
)
MINOR_PROFILE = np.array(
    [6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17]
)


def _chroma(samples: np.ndarray, sample_rate: int) -> np.ndarray:
    frames = frame_signal(samples, frame_size=2048, hop=512)
    window = np.hanning(frames.shape[1]).astype(np.float32)
    spectrum = np.abs(np.fft.rfft(frames * window, axis=1))
    frequencies = np.fft.rfftfreq(2048, d=1.0 / sample_rate)
    chroma = np.zeros(12, dtype=np.float64)
    for index, frequency in enumerate(frequencies):
        if 55.0 <= frequency <= 2000.0:
            midi = 69 + 12 * np.log2(frequency / 440.0)
            pitch_class = int(round(midi)) % 12
            chroma[pitch_class] += float(np.sum(spectrum[:, index]))
    if chroma.sum() <= 1e-9:
        return chroma
    return chroma / chroma.sum()


def _estimate_key(chroma: np.ndarray) -> tuple[str, str, float]:
    if chroma.sum() <= 1e-9:
        return "Unknown", "unknown", 0.0
    best = ("C", "major", -1.0)
    normalized = chroma / (np.linalg.norm(chroma) + 1e-9)
    for root in range(12):
        rotated = np.roll(normalized, -root)
        for mode, profile in (("major", MAJOR_PROFILE), ("minor", MINOR_PROFILE)):
            profile_norm = profile / np.linalg.norm(profile)
            score = float(np.dot(rotated, profile_norm))
            if score > best[2]:
                best = (PITCH_NAMES[root], mode, score)
    return best[0], best[1], max(0.0, best[2])


def _librosa_analysis(path: str) -> dict[str, Any] | None:
    try:
        import librosa  # type: ignore

        samples, sample_rate = librosa.load(path, sr=16_000, mono=True)
        harmonic, percussive = librosa.effects.hpss(samples)
        tempo, _ = librosa.beat.beat_track(y=percussive, sr=sample_rate)
        chroma = librosa.feature.chroma_cqt(y=harmonic, sr=sample_rate).mean(axis=1)
        key, mode, confidence = _estimate_key(chroma)
        return {
            "bpm": round(float(np.atleast_1d(tempo)[0]), 1),
            "key": key,
            "mode": mode,
            "key_confidence": round(confidence, 3),
            "chroma": [round(float(value), 4) for value in chroma],
            "engine": "librosa",
        }
    except Exception:
        return None


def analyze(path: str, samples: np.ndarray, sample_rate: int, settings: Settings) -> dict[str, Any]:
    features = extract_features(samples, sample_rate)
    chroma = _chroma(samples, sample_rate)
    key, mode, key_confidence = _estimate_key(chroma)
    chroma_entropy = 0.0
    if chroma.sum() > 0:
        probabilities = chroma / chroma.sum()
        chroma_entropy = float(-np.sum(probabilities * np.log2(probabilities + 1e-12)) / np.log2(12))

    harmonic = features["harmonic_ratio"]
    tempo_strength = features["tempo_strength"]
    flatness = features["spectral_flatness"]
    bpm = features["bpm"]
    music_score = (
        0.42 * min(1.0, harmonic / 0.65)
        + 0.25 * min(1.0, tempo_strength / 0.35)
        + 0.18 * (1.0 - min(1.0, flatness / 0.45))
        + 0.15 * (1.0 - min(1.0, abs(chroma_entropy - 0.75) / 0.75))
    )
    is_music = bool(music_score >= 0.52 and features["rms"] > 0.005)

    if bpm < 50:
        genre = "Ambient / non-rhythmic"
    elif bpm < 80:
        genre = "Ballad / slow"
    elif bpm < 110:
        genre = "Pop / rock"
    elif bpm < 140:
        genre = "Dance / electronic"
    else:
        genre = "Fast electronic / percussion"

    if not is_music:
        genre = "Speech / non-musical"
    elif flatness > 0.25:
        genre = "Noisy / experimental"
    elif features["frequency_bands"]["low_ratio"] > 0.5:
        genre = "Bass-heavy / electronic"

    if is_music:
        description = (
            f"Musical content detected at approximately {bpm:.0f} BPM in "
            f"{key} {mode}, with a {genre.lower()} character."
        )
    else:
        description = (
            "No strong musical structure was detected. The recording is dominated by "
            "speech, noise, or environmental sound."
        )

    result: dict[str, Any] = {
        "is_music": is_music,
        "music_score": round(float(music_score), 3),
        "bpm": round(float(bpm), 1),
        "tempo_strength": round(float(tempo_strength), 3),
        "key": key,
        "mode": mode,
        "key_confidence": round(float(key_confidence), 3),
        "chroma": [round(float(value), 4) for value in chroma],
        "chroma_entropy": round(chroma_entropy, 3),
        "genre": genre,
        "description": description,
        "engine": "numpy-dsp",
    }

    if settings.ai_mode in {"auto", "real"}:
        librosa_result = _librosa_analysis(path)
        if librosa_result:
            result.update(librosa_result)
            result["engine"] = "librosa"
            if result["bpm"] > 0:
                result["description"] = (
                    f"Musical content detected at approximately {result['bpm']:.0f} BPM in "
                    f"{result['key']} {result['mode']}, with a {genre.lower()} character."
                )
    return result
