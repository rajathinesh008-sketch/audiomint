"""Speech recognition with optional Whisper/AssemblyAI and honest fallback."""

from __future__ import annotations

import json
import re
import time
import urllib.request
from pathlib import Path
from typing import Any

from ..config import Settings

_MODEL_CACHE: dict[tuple[str, str], Any] = {}

HALLUCINATION_PATTERNS = [
    r"thank you for watching",
    r"thanks for watching",
    r"subtitles? by",
    r"subscribe to",
    r"like and subscribe",
    r"see you in the next video",
    r"transcription by",
    r"www\.",
    r"^\s*\[?music\]?\s*$",
    r"^\s*\[?applause\]?\s*$",
    r"^\s*\[?silence\]?\s*$",
    r"^\s*\.+\s*$",
]


def _load_faster_whisper(model_name: str) -> Any:
    key = ("faster-whisper", model_name)
    if key not in _MODEL_CACHE:
        from faster_whisper import WhisperModel  # type: ignore

        _MODEL_CACHE[key] = WhisperModel(model_name, device="cpu", compute_type="int8")
    return _MODEL_CACHE[key]


def _load_openai_whisper(model_name: str) -> Any:
    key = ("openai-whisper", model_name)
    if key not in _MODEL_CACHE:
        import whisper  # type: ignore

        _MODEL_CACHE[key] = whisper.load_model(model_name)
    return _MODEL_CACHE[key]


def _transcribe_faster_whisper(path: Path, model_name: str) -> dict[str, Any]:
    model = _load_faster_whisper(model_name)
    segments, info = model.transcribe(str(path), beam_size=5, vad_filter=True)
    collected = []
    for segment in segments:
        collected.append(
            {
                "start": round(float(segment.start), 2),
                "end": round(float(segment.end), 2),
                "text": str(segment.text).strip(),
                "confidence": round(float(getattr(segment, "avg_logprob", 0.0)), 3),
            }
        )
    return {
        "text": " ".join(item["text"] for item in collected).strip(),
        "segments": collected,
        "language": getattr(info, "language", "unknown"),
        "engine": "faster-whisper",
    }


def _transcribe_openai_whisper(path: Path, model_name: str) -> dict[str, Any]:
    model = _load_openai_whisper(model_name)
    result = model.transcribe(str(path), fp16=False)
    segments = [
        {
            "start": round(float(item.get("start", 0)), 2),
            "end": round(float(item.get("end", 0)), 2),
            "text": str(item.get("text", "")).strip(),
            "confidence": 0.0,
        }
        for item in result.get("segments", [])
    ]
    return {
        "text": str(result.get("text", "")).strip(),
        "segments": segments,
        "language": result.get("language", "unknown"),
        "engine": "openai-whisper",
    }


def _assemblyai_request(method: str, url: str, api_key: str, data: bytes | None = None, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    headers = {"authorization": api_key}
    body = data
    if payload is not None:
        body = json.dumps(payload).encode("utf-8")
        headers["content-type"] = "application/json"
    request = urllib.request.Request(url, data=body, headers=headers, method=method)
    with urllib.request.urlopen(request, timeout=120) as response:  # noqa: S310
        return json.loads(response.read().decode("utf-8"))


def _transcribe_assemblyai(path: Path, api_key: str) -> dict[str, Any]:
    upload = _assemblyai_request(
        "POST", "https://api.assemblyai.com/v2/upload", api_key, data=path.read_bytes()
    )
    audio_url = upload["upload_url"]
    job = _assemblyai_request(
        "POST",
        "https://api.assemblyai.com/v2/transcript",
        api_key,
        payload={"audio_url": audio_url, "speech_model": "best"},
    )
    job_id = job["id"]
    deadline = time.time() + 300
    while time.time() < deadline:
        status = _assemblyai_request(
            "GET", f"https://api.assemblyai.com/v2/transcript/{job_id}", api_key
        )
        if status.get("status") == "completed":
            words = status.get("words") or []
            segments = []
            for utterance in status.get("utterances") or []:
                segments.append(
                    {
                        "start": round(float(utterance.get("start", 0)) / 1000, 2),
                        "end": round(float(utterance.get("end", 0)) / 1000, 2),
                        "text": str(utterance.get("text", "")).strip(),
                        "confidence": round(float(utterance.get("confidence", 0.0)), 3),
                    }
                )
            if not segments and words:
                segments = [
                    {
                        "start": round(float(words[0].get("start", 0)) / 1000, 2),
                        "end": round(float(words[-1].get("end", 0)) / 1000, 2),
                        "text": str(status.get("text", "")).strip(),
                        "confidence": round(float(status.get("confidence", 0.0)), 3),
                    }
                ]
            return {
                "text": str(status.get("text", "")).strip(),
                "segments": segments,
                "language": str(status.get("language_code", "unknown")),
                "engine": "assemblyai",
            }
        if status.get("status") == "error":
            raise RuntimeError(status.get("error", "AssemblyAI transcription failed."))
        time.sleep(3)
    raise TimeoutError("AssemblyAI transcription timed out.")


def clean_transcript(text: str, segments: list[dict[str, Any]]) -> tuple[str, list[dict[str, Any]]]:
    """Remove common Whisper hallucinations and repeated meaningless lines."""

    cleaned_segments: list[dict[str, Any]] = []
    previous = ""
    for segment in segments:
        value = re.sub(r"\s+", " ", str(segment.get("text", ""))).strip()
        if not value:
            continue
        lowered = value.lower()
        if any(re.search(pattern, lowered) for pattern in HALLUCINATION_PATTERNS):
            continue
        if lowered == previous:
            continue
        words = lowered.split()
        if len(words) >= 4 and len(set(words)) <= 2:
            continue
        cleaned_segments.append({**segment, "text": value})
        previous = lowered

    if cleaned_segments:
        text = " ".join(item["text"] for item in cleaned_segments).strip()
    else:
        text = re.sub(r"\s+", " ", text).strip()
        lowered = text.lower()
        if any(re.search(pattern, lowered) for pattern in HALLUCINATION_PATTERNS):
            text = ""
    return text, cleaned_segments


def transcribe(path: str | Path, settings: Settings) -> dict[str, Any]:
    """Transcribe an audio file.

    The returned ``engine`` field records which path actually ran.  If no ASR
    dependency is installed, the function returns an empty transcript and a
    warning instead of inventing speech.
    """

    path = Path(path)
    warnings: list[str] = []
    if settings.ai_mode == "heuristic":
        return {
            "text": "",
            "segments": [],
            "language": "unknown",
            "engine": "unavailable",
            "warnings": [
                "Speech recognition is running in heuristic mode; no ASR model was invoked."
            ],
        }

    errors: list[str] = []
    try:
        result = _transcribe_faster_whisper(path, settings.whisper_model)
        text, segments = clean_transcript(result["text"], result["segments"])
        return {**result, "text": text, "segments": segments, "warnings": warnings}
    except Exception as exc:  # noqa: BLE001
        errors.append(f"faster-whisper: {exc}")

    try:
        result = _transcribe_openai_whisper(path, settings.whisper_model)
        text, segments = clean_transcript(result["text"], result["segments"])
        return {**result, "text": text, "segments": segments, "warnings": warnings}
    except Exception as exc:  # noqa: BLE001
        errors.append(f"openai-whisper: {exc}")

    if settings.assemblyai_api_key:
        try:
            result = _transcribe_assemblyai(path, settings.assemblyai_api_key)
            text, segments = clean_transcript(result["text"], result["segments"])
            return {**result, "text": text, "segments": segments, "warnings": warnings}
        except Exception as exc:  # noqa: BLE001
            errors.append(f"assemblyai: {exc}")

    warnings.append(
        "No speech-recognition engine was available. Install faster-whisper or "
        "set ASSEMBLYAI_API_KEY to enable transcription. The transcript is empty."
    )
    return {
        "text": "",
        "segments": [],
        "language": "unknown",
        "engine": "unavailable",
        "warnings": warnings,
        "debug": errors[-3:],
    }
