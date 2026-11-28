"""MFCC-based speaker segmentation and agglomerative clustering."""

from __future__ import annotations

from typing import Any

import numpy as np

from .audio import frame_signal, mfcc


def _rms_frames(samples: np.ndarray) -> np.ndarray:
    frames = frame_signal(samples, frame_size=512, hop=160)
    return np.sqrt(np.mean(frames**2, axis=1) + 1e-12)


def _speech_regions(samples: np.ndarray, sample_rate: int) -> list[tuple[int, int]]:
    rms = _rms_frames(samples)
    if rms.size == 0:
        return []
    noise_floor = float(np.percentile(rms, 20))
    threshold = max(0.006, noise_floor * 1.8, float(np.percentile(rms, 55)) * 0.55)
    active = rms > threshold
    regions: list[tuple[int, int]] = []
    start: int | None = None
    for index, flag in enumerate(active):
        if flag and start is None:
            start = index
        elif not flag and start is not None:
            regions.append((start, index))
            start = None
    if start is not None:
        regions.append((start, active.size))
    frame_seconds = 160 / float(sample_rate)
    minimum_frames = max(2, int(0.25 / frame_seconds))
    merged: list[tuple[int, int]] = []
    for begin, end in regions:
        if end - begin < minimum_frames:
            continue
        if merged and begin - merged[-1][1] <= 2:
            merged[-1] = (merged[-1][0], end)
        else:
            merged.append((begin, end))
    return merged


def _agglomerative(features: np.ndarray, cluster_count: int) -> np.ndarray:
    count = features.shape[0]
    clusters: list[list[int]] = [[index] for index in range(count)]
    centroids = [features[index].copy() for index in range(count)]
    while len(clusters) > cluster_count:
        best_pair = (0, 1)
        best_distance = float("inf")
        for left in range(len(clusters)):
            for right in range(left + 1, len(clusters)):
                distance = float(np.linalg.norm(centroids[left] - centroids[right]))
                if distance < best_distance:
                    best_distance = distance
                    best_pair = (left, right)
        left, right = best_pair
        clusters[left].extend(clusters[right])
        centroids[left] = np.mean(features[clusters[left]], axis=0)
        del clusters[right]
        del centroids[right]
    labels = np.zeros(count, dtype=int)
    for label, cluster in enumerate(clusters):
        labels[cluster] = label
    return labels


def _silhouette(features: np.ndarray, labels: np.ndarray) -> float:
    unique = np.unique(labels)
    if unique.size < 2 or features.shape[0] <= unique.size:
        return 0.0
    distances = np.linalg.norm(features[:, None, :] - features[None, :, :], axis=2)
    scores = []
    for index in range(features.shape[0]):
        own = labels == labels[index]
        own[index] = False
        if not np.any(own):
            scores.append(0.0)
            continue
        a = float(np.mean(distances[index, own]))
        b = min(
            float(np.mean(distances[index, labels == label]))
            for label in unique
            if label != labels[index]
        )
        scores.append((b - a) / max(a, b, 1e-9))
    return float(np.mean(scores))


def _choose_clusters(features: np.ndarray) -> tuple[np.ndarray, int, float]:
    best_labels = np.zeros(features.shape[0], dtype=int)
    best_count = 1
    best_score = 0.0
    maximum = min(4, features.shape[0])
    for count in range(2, maximum + 1):
        labels = _agglomerative(features, count)
        score = _silhouette(features, labels)
        if score > best_score + 0.02:
            best_labels, best_count, best_score = labels, count, score
    if best_count > 1 and best_score < 0.12:
        return np.zeros(features.shape[0], dtype=int), 1, 0.0
    return best_labels, best_count, best_score


def analyze(samples: np.ndarray, sample_rate: int) -> dict[str, Any]:
    regions = _speech_regions(samples, sample_rate)
    if not regions:
        return {
            "count": 0,
            "segments": [],
            "engine": "mfcc-agglomerative",
            "method": "MFCC + agglomerative clustering + silhouette",
            "speech_ratio": 0.0,
            "warnings": ["No speech-like regions were detected."],
        }

    coefficients = mfcc(samples, sample_rate, n_mfcc=13)
    frame_seconds = 160 / float(sample_rate)
    features = []
    usable_regions = []
    for begin, end in regions:
        begin = min(begin, coefficients.shape[0] - 1)
        end = min(end, coefficients.shape[0])
        if end <= begin:
            continue
        vector = np.mean(coefficients[begin:end], axis=0)
        features.append(vector)
        usable_regions.append((begin, end))
    if not features:
        return {
            "count": 0,
            "segments": [],
            "engine": "mfcc-agglomerative",
            "method": "MFCC + agglomerative clustering + silhouette",
            "speech_ratio": 0.0,
            "warnings": ["Speech regions were too short for speaker analysis."],
        }

    matrix = np.vstack(features).astype(np.float32)
    matrix = matrix / np.maximum(np.linalg.norm(matrix, axis=1, keepdims=True), 1e-6)
    labels, count, score = _choose_clusters(matrix)

    segments = []
    for index, ((begin, end), label) in enumerate(zip(usable_regions, labels)):
        start = round(begin * frame_seconds, 2)
        stop = round(min(end * frame_seconds, samples.size / sample_rate), 2)
        if stop - start < 0.15:
            continue
        confidence = 1.0 / (1.0 + float(np.linalg.norm(matrix[index] - np.mean(matrix[labels == label], axis=0))))
        segments.append(
            {
                "speaker": f"Speaker {int(label) + 1}",
                "start": start,
                "end": stop,
                "duration": round(stop - start, 2),
                "confidence": round(min(0.99, max(0.3, confidence)), 2),
            }
        )

    total_speech = sum(item["duration"] for item in segments)
    return {
        "count": int(count),
        "segments": segments,
        "engine": "mfcc-agglomerative",
        "method": "MFCC + agglomerative clustering + silhouette",
        "silhouette_score": round(score, 3),
        "speech_ratio": round(total_speech / max(samples.size / sample_rate, 1e-6), 3),
        "warnings": [],
    }
