"""Explainable multi-signal emergency risk assessment."""

from __future__ import annotations

from typing import Any

from .signals import find_keywords
from .sound_events import EMERGENCY_WEIGHTS

SEVERITY_BANDS = (
    (20, "PEACEFUL"),
    (40, "INFO"),
    (70, "WARNING"),
    (100, "CRITICAL"),
)
SEVERITY_ORDER = {"PEACEFUL": 0, "INFO": 1, "WARNING": 2, "CRITICAL": 3}


def severity_for(score: int) -> str:
    for upper, label in SEVERITY_BANDS:
        if score <= upper:
            return label
    return "CRITICAL"


def _event_signal(sound_events: dict[str, Any]) -> tuple[float, list[dict[str, Any]], list[str]]:
    labels: dict[str, float] = {}
    for item in sound_events.get("top_labels", []):
        if item.get("category") == "emergency":
            labels[item["label"]] = max(labels.get(item["label"], 0.0), float(item.get("score", 0.0)))
    for item in sound_events.get("events", []):
        if item.get("category") == "emergency":
            labels[item["label"]] = max(labels.get(item["label"], 0.0), float(item.get("score", 0.0)))
    if not labels:
        return 0.0, [], []
    weighted = sorted(
        ((label, EMERGENCY_WEIGHTS.get(label, 8) * score) for label, score in labels.items()),
        key=lambda item: item[1],
        reverse=True,
    )
    contribution = weighted[0][1] + 0.4 * sum(value for _, value in weighted[1:])
    contribution = min(45.0, contribution)
    factors = [
        {
            "signal": "sound_event",
            "label": label,
            "contribution": round(value, 1),
            "detail": f"Emergency-related sound label '{label}' with confidence {labels[label]:.2f}.",
        }
        for label, value in weighted
    ]
    evidence = [
        f"Detected emergency sound '{label}' (confidence {labels[label]:.2f})."
        for label, _ in weighted
    ]
    return contribution, factors, evidence


def _keyword_signal(transcript: str) -> tuple[float, list[dict[str, Any]], list[str]]:
    keywords = find_keywords(transcript)
    if not keywords:
        return 0.0, [], []
    weighted = sorted(
        ((item, item["weight"] * min(2, item["count"])) for item in keywords),
        key=lambda item: item[1],
        reverse=True,
    )
    contribution = weighted[0][1] + 0.35 * sum(value for _, value in weighted[1:])
    contribution = min(40.0, contribution)
    factors = [
        {
            "signal": "transcript",
            "label": item["keyword"],
            "contribution": round(value, 1),
            "detail": f"Distress phrase '{item['keyword']}' appears {item['count']} time(s).",
        }
        for item, value in weighted
    ]
    evidence = [
        f"Transcript cue '{item['keyword']}' (x{item['count']})."
        for item, _ in weighted[:5]
    ]
    return contribution, factors, evidence


def _acoustic_signal(acoustic: dict[str, Any], music: dict[str, Any]) -> tuple[float, list[dict[str, Any]], list[str]]:
    rms = float(acoustic.get("rms", 0.0) or 0.0)
    peak = float(acoustic.get("peak", 0.0) or 0.0)
    centroid = float(acoustic.get("spectral_centroid_hz", 0.0) or 0.0)
    harmonic = float(acoustic.get("harmonic_ratio", 0.0) or 0.0)
    silence = float(acoustic.get("silence_ratio", 0.0) or 0.0)
    contribution = min(9.0, rms * 90.0) + min(3.0, peak * 4.0)
    contribution += 2.0 if centroid > 2200 and rms > 0.05 and harmonic < 0.45 else 0.0
    contribution += 2.0 if silence < 0.1 and rms > 0.04 else 0.0
    contribution *= max(0.25, 1.0 - 0.5 * silence)
    if music.get("is_music"):
        contribution *= 0.55
    contribution = min(15.0, contribution)
    factors = [
        {
            "signal": "acoustic",
            "label": "energy",
            "contribution": round(contribution, 1),
            "detail": (
                f"RMS {rms:.3f}, peak {peak:.3f}, spectral centroid {centroid:.0f} Hz, "
                f"silence ratio {silence:.2f}."
            ),
        }
    ]
    evidence = []
    if rms >= 0.05:
        evidence.append(f"Elevated acoustic energy (RMS {rms:.3f}).")
    if centroid > 2200 and rms > 0.05:
        evidence.append(f"Bright, high-frequency content (centroid {centroid:.0f} Hz).")
    if silence > 0.6:
        evidence.append("Much of the recording is near-silent, lowering confidence.")
    return contribution, factors, evidence


def _context_signal(context: dict[str, Any]) -> tuple[float, list[dict[str, Any]], list[str]]:
    assessment = context.get("emergency_assessment", {}) or {}
    level = str(assessment.get("level", "none")).lower()
    mapping = {"none": 0.0, "low": 4.0, "moderate": 12.0, "high": 22.0}
    contribution = mapping.get(level, 0.0)
    if contribution <= 0:
        return 0.0, [], []
    explanation = str(assessment.get("explanation", "")).strip()
    factors = [
        {
            "signal": "context",
            "label": level,
            "contribution": contribution,
            "detail": explanation or f"Contextual assessment level: {level}.",
        }
    ]
    evidence = [f"Contextual interpretation level: {level}."] if explanation else []
    return contribution, factors, evidence


def _category(
    transcript: str,
    sound_events: dict[str, Any],
    score: int,
) -> str:
    if score < 41:
        return "General"
    keywords = find_keywords(transcript)
    category_scores = {"Medical": 0.0, "Police": 0.0, "Fire/Rescue": 0.0}
    for item in keywords:
        if item["category"] in category_scores:
            category_scores[item["category"]] += item["weight"]
    labels = {
        item["label"]
        for item in sound_events.get("top_labels", [])
        if item.get("category") == "emergency"
    }
    for label in labels:
        if label in {"fire", "smoke_alarm", "alarm"}:
            category_scores["Fire/Rescue"] += 12
        elif label in {"gunshot", "glass_breaking", "shout"}:
            category_scores["Police"] += 12
        elif label in {"scream", "crash", "explosion"}:
            category_scores["Medical"] += 8
    best = max(category_scores, key=category_scores.get)
    return best if category_scores[best] > 0 else "General"


def assess(
    acoustic: dict[str, Any],
    transcript: str,
    speakers: dict[str, Any],
    sound_events: dict[str, Any],
    music: dict[str, Any],
    context: dict[str, Any],
    auto_notify_severity: str = "WARNING",
) -> dict[str, Any]:
    event_score, event_factors, event_evidence = _event_signal(sound_events)
    keyword_score, keyword_factors, keyword_evidence = _keyword_signal(transcript)
    acoustic_score, acoustic_factors, acoustic_evidence = _acoustic_signal(acoustic, music)
    context_score, context_factors, context_evidence = _context_signal(context)

    factors = event_factors + keyword_factors + acoustic_factors + context_factors
    evidence = event_evidence + keyword_evidence + acoustic_evidence + context_evidence

    raw = event_score + keyword_score + acoustic_score + context_score
    if music.get("is_music"):
        mitigation = 10.0 if not keyword_factors and not event_factors else 3.0
        raw -= mitigation
        factors.append(
            {
                "signal": "music_mitigation",
                "label": "music_context",
                "contribution": -mitigation,
                "detail": (
                    "Musical structure can explain high energy or harmonic content. "
                    "It reduces but does not suppress other evidence."
                ),
            }
        )
        evidence.append("Musical structure detected; acoustic energy was partially discounted.")

    if int(speakers.get("count", 0) or 0) >= 3 and keyword_factors:
        raw += 3.0
        factors.append(
            {
                "signal": "speaker_context",
                "label": "multiple_speakers",
                "contribution": 3.0,
                "detail": "Three or more speaker segments overlap with distress language.",
            }
        )

    score = int(round(max(0.0, min(100.0, raw))))
    severity = severity_for(score)
    category = _category(transcript, sound_events, score)
    threshold = (auto_notify_severity or "WARNING").upper()
    should_notify = threshold != "NEVER" and SEVERITY_ORDER.get(severity, 0) >= SEVERITY_ORDER.get(threshold, 2)

    if severity == "CRITICAL":
        response = (
            f"Treat this as a possible {category.lower()} emergency. Verify the evidence "
            "immediately, contact the configured emergency contact, and escalate to "
            "professional emergency services if the situation is confirmed."
        )
    elif severity == "WARNING":
        response = (
            f"Review the recording and the {category.lower()} evidence promptly. Contact "
            "the configured recipient if the situation is confirmed. Do not treat this "
            "automated assessment as a confirmed emergency."
        )
    elif severity == "INFO":
        response = (
            "Some weak signals were detected. Review the transcript and sound events at "
            "the indicated timestamps; no immediate notification is required by default."
        )
    else:
        response = (
            "No meaningful emergency signal was found. Continue normal monitoring and "
            "retain the report for reference."
        )

    if severity in {"WARNING", "CRITICAL"}:
        reasoning = (
            f"The score is {score}/100 ({severity}). Emergency sound evidence contributed "
            f"{event_score:.1f}, distress language {keyword_score:.1f}, acoustic energy "
            f"{acoustic_score:.1f}, and contextual interpretation {context_score:.1f}. "
        )
        if music.get("is_music"):
            reasoning += "Musical context reduced the acoustic contribution because a performance can explain high energy. "
        reasoning += (
            "The result is a decision-support assessment, not a certified emergency determination. "
            "A human reviewer must verify the evidence."
        )
    else:
        reasoning = (
            f"The score is {score}/100 ({severity}). The available sound, language, acoustic, "
            "and contextual signals do not combine into strong evidence of an emergency. "
            "This is a low-confidence result and does not guarantee that no emergency is present."
        )

    return {
        "score": score,
        "severity": severity,
        "category": category,
        "risk_factors": factors,
        "evidence": evidence,
        "reasoning": reasoning,
        "recommended_response": response,
        "should_notify": should_notify,
        "notify_threshold": threshold,
        "signal_scores": {
            "sound_events": round(event_score, 1),
            "transcript": round(keyword_score, 1),
            "acoustic": round(acoustic_score, 1),
            "context": round(context_score, 1),
        },
        "bands": {"PEACEFUL": "0-20", "INFO": "21-40", "WARNING": "41-70", "CRITICAL": "71-100"},
    }
