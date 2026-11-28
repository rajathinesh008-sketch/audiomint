"""Audio decoding, normalization, feature extraction, and waveform helpers.

The module uses soundfile when available, then FFmpeg, then the standard
library ``wave`` module.  Feature extraction is implemented with NumPy so the
pipeline remains usable on machines where librosa or SciPy are not installed.
"""

from __future__ import annotations

import math
import shutil
import subprocess
import wave
from pathlib import Path
from typing import Any

import numpy as np


class AudioError(RuntimeError):
    """Raised when an audio file cannot be decoded or analysed."""


TARGET_SAMPLE_RATE = 16_000
FRAME_SIZE = 1024
HOP_SIZE = 256


def _ffmpeg_executable() -> str | None:
    executable = shutil.which("ffmpeg")
    if executable:
        return executable
    try:
        import imageio_ffmpeg  # type: ignore

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return None


def _read_with_soundfile(path: Path) -> tuple[np.ndarray, int]:
    import soundfile as sf  # type: ignore

    data, sample_rate = sf.read(str(path), dtype="float32", always_2d=True)
    if data.size == 0:
        raise AudioError("The audio file contains no samples.")
    return data, int(sample_rate)


def _read_with_wave(path: Path) -> tuple[np.ndarray, int]:
    with wave.open(str(path), "rb") as handle:
        channels = handle.getnchannels()
        width = handle.getsampwidth()
        sample_rate = handle.getframerate()
        frames = handle.readframes(handle.getnframes())
    if width == 1:
        data = (np.frombuffer(frames, dtype=np.uint8).astype(np.float32) - 128.0) / 128.0
    elif width == 2:
        data = np.frombuffer(frames, dtype="<i2").astype(np.float32) / 32768.0
    elif width == 3:
        raw = np.frombuffer(frames, dtype=np.uint8).reshape(-1, 3)
        values = (
            raw[:, 0].astype(np.int32)
            | (raw[:, 1].astype(np.int32) << 8)
            | (raw[:, 2].astype(np.int32) << 16)
        )
        values = np.where(values & 0x800000, values - 0x1000000, values)
        data = values.astype(np.float32) / 8388608.0
    elif width == 4:
        data = np.frombuffer(frames, dtype="<i4").astype(np.float32) / 2147483648.0
    else:
        raise AudioError(f"Unsupported WAV sample width: {width} bytes.")
    if channels > 1:
        data = data.reshape(-1, channels)
    else:
        data = data.reshape(-1, 1)
    return data, int(sample_rate)


def _read_with_ffmpeg(path: Path) -> tuple[np.ndarray, int]:
    executable = _ffmpeg_executable()
    if not executable:
        raise AudioError("FFmpeg is not available.")
    command = [
        executable,
        "-v",
        "error",
        "-i",
        str(path),
        "-f",
        "f32le",
        "-acodec",
        "pcm_f32le",
        "-ac",
        "2",
        "-ar",
        str(TARGET_SAMPLE_RATE),
        "pipe:1",
    ]
    completed = subprocess.run(command, capture_output=True, check=False)
    if completed.returncode != 0 or not completed.stdout:
        detail = completed.stderr.decode("utf-8", "replace").strip()[:300]
        raise AudioError(f"FFmpeg could not decode the file. {detail}")
    data = np.frombuffer(completed.stdout, dtype="<f4").astype(np.float32)
    return data.reshape(-1, 2), TARGET_SAMPLE_RATE


def read_audio(
    path: str | Path,
    *,
    target_sample_rate: int = TARGET_SAMPLE_RATE,
    max_seconds: int | None = None,
) -> tuple[np.ndarray, int]:
    """Read an audio file and return mono float32 samples at the target rate."""

    path = Path(path)
    if not path.exists():
        raise AudioError("The audio file does not exist.")

    errors: list[str] = []
    data: np.ndarray | None = None
    sample_rate = target_sample_rate

    for reader in (_read_with_soundfile, _read_with_wave, _read_with_ffmpeg):
        try:
            data, sample_rate = reader(path)
            break
        except Exception as exc:  # noqa: BLE001 - fallback chain
            errors.append(f"{reader.__name__}: {exc}")

    if data is None:
        raise AudioError("Unable to decode the audio file. " + " | ".join(errors))

    samples = to_mono(data)
    if sample_rate != target_sample_rate:
        samples = resample_audio(samples, sample_rate, target_sample_rate)
        sample_rate = target_sample_rate
    if max_seconds and max_seconds > 0:
        samples = samples[: int(max_seconds * sample_rate)]
    if samples.size == 0:
        raise AudioError("The audio file contains no usable samples.")
    samples = np.nan_to_num(samples, nan=0.0, posinf=0.0, neginf=0.0)
    peak = float(np.max(np.abs(samples))) if samples.size else 0.0
    if peak > 1.0:
        samples = samples / peak
    return samples.astype(np.float32), sample_rate


def to_mono(data: np.ndarray) -> np.ndarray:
    if data.ndim == 1:
        return data.astype(np.float32)
    if data.shape[1] == 1:
        return data[:, 0].astype(np.float32)
    return np.mean(data, axis=1, dtype=np.float32)


def resample_audio(samples: np.ndarray, source_rate: int, target_rate: int) -> np.ndarray:
    if source_rate == target_rate or samples.size == 0:
        return samples.astype(np.float32)
    duration = samples.size / float(source_rate)
    target_length = max(1, int(round(duration * target_rate)))
    source_positions = np.arange(samples.size, dtype=np.float64)
    target_positions = np.linspace(0, samples.size - 1, target_length)
    return np.interp(target_positions, source_positions, samples).astype(np.float32)


def write_wav(path: str | Path, samples: np.ndarray, sample_rate: int) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    samples = np.asarray(samples, dtype=np.float32).reshape(-1)
    samples = np.clip(samples, -1.0, 1.0)
    pcm = (samples * 32767.0).astype("<i2")
    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(int(sample_rate))
        handle.writeframes(pcm.tobytes())
    return path


def frame_signal(samples: np.ndarray, frame_size: int = FRAME_SIZE, hop: int = HOP_SIZE) -> np.ndarray:
    if samples.size < frame_size:
        padded = np.pad(samples, (0, frame_size - samples.size))
        return padded.reshape(1, -1)
    frame_count = 1 + (samples.size - frame_size) // hop
    shape = (frame_count, frame_size)
    strides = (samples.strides[0] * hop, samples.strides[0])
    return np.lib.stride_tricks.as_strided(samples, shape=shape, strides=strides).copy()


def _spectral_features(frames: np.ndarray, sample_rate: int) -> dict[str, np.ndarray]:
    window = np.hanning(frames.shape[1]).astype(np.float32)
    spectrum = np.abs(np.fft.rfft(frames * window, axis=1)).astype(np.float32)
    power = spectrum**2
    frequencies = np.fft.rfftfreq(frames.shape[1], d=1.0 / sample_rate).astype(np.float32)
    total = np.maximum(power.sum(axis=1), 1e-12)
    centroid = (power * frequencies).sum(axis=1) / total
    cumulative = np.cumsum(power, axis=1)
    rolloff_index = np.argmax(cumulative >= 0.85 * cumulative[:, -1:], axis=1)
    rolloff = frequencies[rolloff_index]
    geometric = np.exp(np.mean(np.log(np.maximum(power, 1e-12)), axis=1))
    arithmetic = np.mean(power, axis=1) + 1e-12
    flatness = geometric / arithmetic
    bandwidth = np.sqrt((power * (frequencies[None, :] - centroid[:, None]) ** 2).sum(axis=1) / total)
    return {
        "centroid": centroid,
        "rolloff": rolloff,
        "flatness": flatness,
        "bandwidth": bandwidth,
        "spectrum": spectrum,
        "frequencies": frequencies,
    }


def _autocorrelation_pitch(samples: np.ndarray, sample_rate: int) -> tuple[float, float]:
    """Return an estimated fundamental frequency and harmonic ratio."""

    if samples.size < sample_rate // 20:
        return 0.0, 0.0
    segment = samples[: min(samples.size, sample_rate * 2)]
    segment = segment - float(np.mean(segment))
    energy = float(np.dot(segment, segment))
    if energy <= 1e-9:
        return 0.0, 0.0
    correlation = np.correlate(segment, segment, mode="full")[segment.size - 1 :]
    correlation /= max(correlation[0], 1e-12)
    min_lag = max(1, int(sample_rate / 400))
    max_lag = min(segment.size - 1, int(sample_rate / 60))
    if max_lag <= min_lag:
        return 0.0, 0.0
    region = correlation[min_lag:max_lag]
    if region.size == 0:
        return 0.0, 0.0
    best = int(np.argmax(region)) + min_lag
    strength = float(np.clip(correlation[best], 0.0, 1.0))
    frequency = sample_rate / best if best > 0 else 0.0
    return float(frequency), strength


def _estimate_bpm(onset_envelope: np.ndarray, frame_rate: float) -> tuple[float, float]:
    if onset_envelope.size < 8 or float(np.max(onset_envelope)) <= 1e-8:
        return 0.0, 0.0
    envelope = onset_envelope - float(np.mean(onset_envelope))
    correlation = np.correlate(envelope, envelope, mode="full")[envelope.size - 1 :]
    if correlation[0] <= 1e-9:
        return 0.0, 0.0
    correlation /= correlation[0]
    min_lag = max(1, int(frame_rate * 60 / 200))
    max_lag = min(envelope.size - 1, int(frame_rate * 60 / 40))
    if max_lag <= min_lag:
        return 0.0, 0.0
    region = correlation[min_lag:max_lag]
    best = int(np.argmax(region)) + min_lag
    strength = float(np.clip(correlation[best], 0.0, 1.0))
    bpm = 60.0 * frame_rate / best
    while bpm < 60:
        bpm *= 2
    while bpm > 200:
        bpm /= 2
    return float(bpm), strength


def extract_features(samples: np.ndarray, sample_rate: int) -> dict[str, Any]:
    samples = np.asarray(samples, dtype=np.float32)
    duration = samples.size / float(sample_rate)
    frames = frame_signal(samples)
    rms_frames = np.sqrt(np.mean(frames**2, axis=1) + 1e-12)
    peak = float(np.max(np.abs(samples))) if samples.size else 0.0
    rms = float(np.sqrt(np.mean(samples**2) + 1e-12))
    spectral = _spectral_features(frames, sample_rate)
    zero_crossing = np.mean(np.abs(np.diff(np.signbit(frames), axis=1)), axis=1)
    frame_rate = sample_rate / HOP_SIZE
    flux = np.maximum(0.0, np.diff(spectral["spectrum"], axis=0)).sum(axis=1)
    if flux.size:
        flux = np.concatenate([[0.0], flux])
        flux = flux / (float(np.max(flux)) + 1e-9)
    bpm, tempo_strength = _estimate_bpm(flux, frame_rate)
    pitch, harmonic_ratio = _autocorrelation_pitch(samples, sample_rate)

    low_band = float(spectral["spectrum"][:, spectral["frequencies"] < 250].sum())
    mid_band = float(
        spectral["spectrum"][
            :,
            (spectral["frequencies"] >= 250) & (spectral["frequencies"] < 2000),
        ].sum()
    )
    high_band = float(spectral["spectrum"][:, spectral["frequencies"] >= 2000].sum())
    band_total = max(low_band + mid_band + high_band, 1e-9)

    silence_threshold = max(0.01, float(np.percentile(rms_frames, 20)) * 0.5)
    silence_ratio = float(np.mean(rms_frames < silence_threshold))

    bucket_count = min(40, max(4, int(math.ceil(duration * 2))))
    bucket_edges = np.linspace(0, samples.size, bucket_count + 1, dtype=int)
    energy_profile: list[float] = []
    for start, end in zip(bucket_edges[:-1], bucket_edges[1:]):
        segment = samples[start:end]
        energy_profile.append(round(float(np.sqrt(np.mean(segment**2) + 1e-12)), 4) if segment.size else 0.0)

    dynamic_range_db = 20.0 * math.log10(max(peak, 1e-6) / max(rms, 1e-6))
    clipping_ratio = float(np.mean(np.abs(samples) >= 0.999))

    return {
        "duration_seconds": round(duration, 3),
        "sample_rate": int(sample_rate),
        "channels": 1,
        "rms": round(rms, 5),
        "peak": round(peak, 5),
        "crest_factor": round(peak / max(rms, 1e-6), 3),
        "dynamic_range_db": round(dynamic_range_db, 2),
        "zero_crossing_rate": round(float(np.mean(zero_crossing)), 5),
        "spectral_centroid_hz": round(float(np.mean(spectral["centroid"])), 2),
        "spectral_bandwidth_hz": round(float(np.mean(spectral["bandwidth"])), 2),
        "spectral_rolloff_hz": round(float(np.mean(spectral["rolloff"])), 2),
        "spectral_flatness": round(float(np.mean(spectral["flatness"])), 5),
        "harmonic_ratio": round(harmonic_ratio, 4),
        "estimated_f0_hz": round(pitch, 2),
        "bpm": round(bpm, 1),
        "tempo_strength": round(tempo_strength, 4),
        "frequency_bands": {
            "low_ratio": round(low_band / band_total, 4),
            "mid_ratio": round(mid_band / band_total, 4),
            "high_ratio": round(high_band / band_total, 4),
        },
        "energy_profile": energy_profile,
        "silence_ratio": round(silence_ratio, 4),
        "clipping_ratio": round(clipping_ratio, 5),
        "frame_count": int(frames.shape[0]),
        "engine": "numpy-dsp",
    }


def waveform_envelope(samples: np.ndarray, buckets: int = 480) -> list[dict[str, float]]:
    samples = np.asarray(samples, dtype=np.float32)
    if samples.size == 0:
        return []
    buckets = max(16, min(buckets, 1200))
    edges = np.linspace(0, samples.size, buckets + 1, dtype=int)
    envelope: list[dict[str, float]] = []
    for start, end in zip(edges[:-1], edges[1:]):
        segment = samples[start:end]
        if segment.size == 0:
            envelope.append({"min": 0.0, "max": 0.0, "rms": 0.0})
            continue
        envelope.append(
            {
                "min": round(float(np.min(segment)), 4),
                "max": round(float(np.max(segment)), 4),
                "rms": round(float(np.sqrt(np.mean(segment**2))), 4),
            }
        )
    return envelope


def mel_filterbank(sample_rate: int, n_fft: int, n_mels: int = 40, f_min: float = 20.0, f_max: float | None = None) -> np.ndarray:
    f_max = f_max or sample_rate / 2.0

    def hz_to_mel(value: float) -> float:
        return 2595.0 * math.log10(1.0 + value / 700.0)

    def mel_to_hz(value: float) -> float:
        return 700.0 * (10 ** (value / 2595.0) - 1.0)

    mel_points = np.linspace(hz_to_mel(f_min), hz_to_mel(f_max), n_mels + 2)
    hz_points = np.array([mel_to_hz(point) for point in mel_points])
    bins = np.floor((n_fft + 1) * hz_points / sample_rate).astype(int)
    filters = np.zeros((n_mels, n_fft // 2 + 1), dtype=np.float32)
    for index in range(1, n_mels + 1):
        left, center, right = bins[index - 1], bins[index], bins[index + 1]
        center = max(center, left + 1)
        right = max(right, center + 1)
        for bin_index in range(left, min(center, filters.shape[1])):
            filters[index - 1, bin_index] = (bin_index - left) / max(center - left, 1)
        for bin_index in range(center, min(right, filters.shape[1])):
            filters[index - 1, bin_index] = (right - bin_index) / max(right - center, 1)
    return filters


def mfcc(samples: np.ndarray, sample_rate: int, n_mfcc: int = 13) -> np.ndarray:
    frames = frame_signal(np.asarray(samples, dtype=np.float32), frame_size=512, hop=160)
    window = np.hamming(frames.shape[1]).astype(np.float32)
    spectrum = np.abs(np.fft.rfft(frames * window, axis=1)) ** 2
    filters = mel_filterbank(sample_rate, 512, n_mels=40)
    mel_energy = np.maximum(spectrum @ filters.T, 1e-10)
    log_mel = np.log(mel_energy)
    indices = np.arange(n_mfcc)[:, None]
    dct = np.cos(np.pi / 40 * (indices + 0.5) * np.arange(40)[None, :])
    coefficients = log_mel @ dct.T
    coefficients -= np.mean(coefficients, axis=0, keepdims=True)
    std = np.std(coefficients, axis=0, keepdims=True)
    return (coefficients / np.maximum(std, 1e-6)).astype(np.float32)


def bandpass(samples: np.ndarray, sample_rate: int, low: float, high: float) -> np.ndarray:
    if samples.size == 0:
        return samples
    spectrum = np.fft.rfft(samples)
    frequencies = np.fft.rfftfreq(samples.size, d=1.0 / sample_rate)
    mask = (frequencies >= low) & (frequencies <= high)
    return np.fft.irfft(spectrum * mask, n=samples.size).astype(np.float32)


def lowpass(samples: np.ndarray, sample_rate: int, cutoff: float) -> np.ndarray:
    return bandpass(samples, sample_rate, 0.0, cutoff)


def highpass(samples: np.ndarray, sample_rate: int, cutoff: float) -> np.ndarray:
    if samples.size == 0:
        return samples
    spectrum = np.fft.rfft(samples)
    frequencies = np.fft.rfftfreq(samples.size, d=1.0 / sample_rate)
    mask = frequencies >= cutoff
    return np.fft.irfft(spectrum * mask, n=samples.size).astype(np.float32)


def probe_metadata(path: str | Path) -> dict[str, Any]:
    """Return full-file metadata without decoding the whole recording."""

    path = Path(path)
    try:
        import soundfile as sf  # type: ignore

        info = sf.info(str(path))
        return {
            "duration_seconds": round(float(info.frames) / float(info.samplerate), 3),
            "sample_rate": int(info.samplerate),
            "channels": int(info.channels),
        }
    except Exception:
        pass
    try:
        with wave.open(str(path), "rb") as handle:
            return {
                "duration_seconds": round(handle.getnframes() / float(handle.getframerate()), 3),
                "sample_rate": int(handle.getframerate()),
                "channels": int(handle.getnchannels()),
            }
    except Exception:
        pass
    try:
        samples, sample_rate = read_audio(path, max_seconds=30)
        return {
            "duration_seconds": round(samples.size / float(sample_rate), 3),
            "sample_rate": sample_rate,
            "channels": 1,
        }
    except Exception:
        return {"duration_seconds": 0.0, "sample_rate": 0, "channels": 0}
