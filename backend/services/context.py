"""Contextual interpretation with Gemini and a deterministic local fallback."""

from __future__ import annotations

import json
import re
import urllib.error
import urllib.request
from typing import Any

from ..config import Settings
from .signals import find_keywords


def _prompt(
    transcript: str,
    speakers: dict[str, Any],
    sound_events: dict[str, Any],
    music: dict[str, Any],
    acoustic: dict[str, Any],
    sources: dict[str, Any],
) -> str:
    payload = {
        "transcript": transcript[:6000] or "(no speech recognised)",
        "speaker_count": speakers.get("count", 0),
        "speaker_segments": speakers.get("segments", [])[:20],
        "sound_events": sound_events.get("top_labels", [])[:12],
        "sound_event_timeline": sound_events.get("events", [])[:30],
        "music": {
            "is_music": music.get("is_music"),
            "bpm": music.get("bpm"),
            "key": music.get("key"),
            "mode": music.get("mode"),
            "genre": music.get("genre"),
            "description": music.get("description"),
        },
        "acoustic": {
            "duration_seconds": acoustic.get("duration_seconds"),
            "rms": acoustic.get("rms"),
            "peak": acoustic.get("peak"),
            "spectral_centroid_hz": acoustic.get("spectral_centroid_hz"),
            "silence_ratio": acoustic.get("silence_ratio"),
            "bpm": acoustic.get("bpm"),
        },
        "separated_stems": [stem.get("name") for stem in sources.get("stems", [])],
    }
    return (
        "You are the contextual interpretation stage of AudioMind, a decision-support "
        "audio intelligence prototype. Analyse the supplied evidence. Do not invent "
        "facts that are not present. Distinguish clearly between what was observed and "
        "what you infer. Return ONLY a JSON object with these keys: "
        "scene_description (string), sound_interpretation (string), "
        "emergency_assessment (object with level: none|low|moderate|high, "
        "explanation: string), summary (string), notable_observations (array of strings). "
        "The system is not a certified emergency service and must not claim certainty.\n\n"
        "EVIDENCE:\n"
        + json.dumps(payload, ensure_ascii=False, indent=2)
    )


def _gemini(prompt: str, settings: Settings) -> dict[str, Any] | None:
    if not settings.gemini_api_key:
        return None
    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"{settings.gemini_model}:generateContent?key={settings.gemini_api_key}"
    )
    body = json.dumps(
        {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": 0.2,
                "responseMimeType": "application/json",
            },
        }
    ).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=90) as response:  # noqa: S310
            data = json.loads(response.read().decode("utf-8"))
        text = data["candidates"][0]["content"]["parts"][0]["text"]
        text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.MULTILINE).strip()
        parsed = json.loads(text)
        if not isinstance(parsed, dict):
            return None
        return {
            "scene_description": str(parsed.get("scene_description", "")).strip(),
            "sound_interpretation": str(parsed.get("sound_interpretation", "")).strip(),
            "emergency_assessment": parsed.get("emergency_assessment", {}),
            "summary": str(parsed.get("summary", "")).strip(),
            "notable_observations": list(parsed.get("notable_observations", []))[:10],
            "engine": "gemini",
            "model": settings.gemini_model,
        }
    except (urllib.error.URLError, KeyError, IndexError, TypeError, ValueError):
        return None


def _fallback(
    transcript: str,
    speakers: dict[str, Any],
    sound_events: dict[str, Any],
    music: dict[str, Any],
    acoustic: dict[str, Any],
    sources: dict[str, Any],
) -> dict[str, Any]:
    duration = float(acoustic.get("duration_seconds", 0) or 0)
    labels = [item["label"] for item in sound_events.get("top_labels", [])[:5]]
    emergency_labels = [
        item["label"]
        for item in sound_events.get("top_labels", [])
        if item.get("category") == "emergency"
    ]
    keywords = find_keywords(transcript)
    speaker_count = int(speakers.get("count", 0) or 0)

    scene_parts = [f"The recording is {duration:.1f} seconds long."]
    if transcript:
        scene_parts.append(
            f"Speech was transcribed with {speaker_count or 'an unknown number of'} "
            f"speaker(s) and contains {len(transcript.split())} words."
        )
    else:
        scene_parts.append("No usable speech transcript was produced.")
    if labels:
        scene_parts.append("The dominant sound labels are " + ", ".join(labels) + ".")
    if music.get("is_music"):
        scene_parts.append(
            f"Musical structure was detected at approximately {music.get('bpm', 0):.0f} BPM."
        )
    if sources.get("stems"):
        scene_parts.append(
            "Separated stems are available for " + ", ".join(stem["name"] for stem in sources["stems"]) + "."
        )

    if emergency_labels:
        interpretation = (
            "Emergency-related labels were detected: "
            + ", ".join(emergency_labels)
            + ". These labels are evidence, not a confirmed incident; they must be "
            "reviewed together with the transcript and acoustic context."
        )
        level = "high" if len(emergency_labels) >= 2 else "moderate"
    elif keywords:
        interpretation = (
            "No emergency sound label dominated, but the transcript contains distress "
            "language such as "
            + ", ".join(item["keyword"] for item in keywords[:4])
            + ". The context should be reviewed."
        )
        level = "moderate"
    elif music.get("is_music") and not transcript:
        interpretation = (
            "The recording is dominated by musical content. High acoustic energy in this "
            "case is more likely to reflect a performance than an emergency."
        )
        level = "low"
    else:
        interpretation = (
            "No strong emergency signal was found in the available evidence. The result "
            "is a low-confidence assessment, not a guarantee of safety."
        )
        level = "none" if not labels else "low"

    summary = (
        f"AudioMind combined {len(labels)} sound label(s), "
        f"{len(keywords)} distress cue(s), speaker analysis, music analysis, and acoustic "
        f"features. The contextual assessment level is {level}."
    )
    observations = []
    if emergency_labels:
        observations.append("Emergency labels: " + ", ".join(emergency_labels))
    if keywords:
        observations.append("Distress language: " + ", ".join(item["keyword"] for item in keywords[:5]))
    if music.get("is_music"):
        observations.append(f"Music detected: {music.get('genre', 'musical content')}")
    if acoustic.get("silence_ratio", 0) > 0.5:
        observations.append("More than half of the recording is near-silent.")
    return {
        "scene_description": " ".join(scene_parts),
        "sound_interpretation": interpretation,
        "emergency_assessment": {"level": level, "explanation": interpretation},
        "summary": summary,
        "notable_observations": observations,
        "engine": "heuristic-context",
    }


def analyze(
    transcript: str,
    speakers: dict[str, Any],
    sound_events: dict[str, Any],
    music: dict[str, Any],
    acoustic: dict[str, Any],
    sources: dict[str, Any],
    settings: Settings,
) -> dict[str, Any]:
    warnings: list[str] = []
    if settings.gemini_api_key and settings.ai_mode in {"auto", "real"}:
        result = _gemini(
            _prompt(transcript, speakers, sound_events, music, acoustic, sources),
            settings,
        )
        if result:
            return {**result, "warnings": warnings}
        warnings.append(
            "Gemini was configured but did not return a usable response; the local "
            "contextual fallback was used."
        )
    elif settings.ai_mode in {"auto", "real"}:
        warnings.append(
            "GEMINI_API_KEY is not configured; the local contextual fallback was used."
        )
    fallback = _fallback(transcript, speakers, sound_events, music, acoustic, sources)
    return {**fallback, "warnings": warnings}
