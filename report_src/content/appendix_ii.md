# APPENDIX II – ILLUSTRATIVE IMPLEMENTATION PATTERNS

## A2.1 Purpose and Status of This Appendix

The AudioMind source tree was not present in the workspace from which this report was prepared. This appendix therefore does not reproduce project files, and it does not claim that any listing below is verbatim project code. Instead, it presents reference patterns that illustrate how the documented behaviour of each core module can be implemented with the technologies named in this report. Function names, route paths, table names, and internal data structures are illustrative. They may differ from the implementation.

The purpose of the appendix is explanatory. It shows the shape of the solution: how a password is derived and verified, how an upload becomes a job, how the decoding fallback chain works, how a model output is converted into a report field, and how the risk assessment and notification path can be assembled. The listings are deliberately compact. They omit production concerns such as comprehensive validation, structured logging, retries, rate limiting, secret rotation, and full error taxonomy, because those concerns are discussed in the chapters rather than demonstrated here.

Every listing is marked as an illustrative pattern. The listings must not be treated as a deployment guide, as a security review, or as evidence that the corresponding feature has passed a particular test. Where the project documentation records a specific value, such as the Whisper model variant, the AudioSet model identifier, the risk bands, or the session lifetime, the listing uses that value. Where the documentation does not record a value, the listing uses a clearly local example and says so.

## A2.2 Authentication and Session Handling

The authentication module stores a derived password rather than the plaintext password. The documented configuration uses PBKDF2-HMAC-SHA256 with approximately 100,000 iterations. A random salt is generated per account, and the derived value is compared in constant time. A successful login creates a server-side session with an expiry of approximately twenty-four hours.

The following pattern uses the synchronous `sqlite3` interface to keep the example compact. The project uses `aiosqlite`; the SQL and the derivation logic are the same, but the calls are awaited.

```python
# Illustrative pattern, not verbatim project code.
import hashlib
import hmac
import secrets
import sqlite3
import time

PBKDF2_ITERATIONS = 100_000
SESSION_TTL_SECONDS = 24 * 60 * 60


def hash_password(password: str, salt: bytes | None = None) -> tuple[str, str]:
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS
    )
    return salt.hex(), digest.hex()


def verify_password(password: str, salt_hex: str, expected_hex: str) -> bool:
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        bytes.fromhex(salt_hex),
        PBKDF2_ITERATIONS,
    )
    return hmac.compare_digest(digest.hex(), expected_hex)


def create_session(db: sqlite3.Connection, user_id: int) -> str:
    token = secrets.token_urlsafe(32)
    expires_at = int(time.time()) + SESSION_TTL_SECONDS
    db.execute(
        "INSERT INTO sessions (token, user_id, expires_at) VALUES (?, ?, ?)",
        (token, user_id, expires_at),
    )
    db.commit()
    return token


def require_user(db: sqlite3.Connection, token: str) -> int:
    row = db.execute(
        "SELECT user_id, expires_at FROM sessions WHERE token = ?", (token,)
    ).fetchone()
    if row is None or row[1] < int(time.time()):
        raise PermissionError("invalid or expired session")
    return int(row[0])
```

The pattern separates credential verification from session lookup. That separation allows the session dependency to be reused by every protected route. It also makes the expiry check explicit. In a production system the session token should be stored as a hash rather than as a bearer value, and the session record should be revoked on logout and on password change. The project documentation does not state that these additional measures are implemented, so the report does not claim them.

## A2.3 Audio Upload and Job Creation

The upload endpoint receives a file, validates its extension, stores it under a generated name, creates an audio record, creates a job, and schedules the pipeline. The response returns the job identifier rather than waiting for the analysis. This is the asynchronous contract described in Chapters 7 and 10.

```python
# Illustrative pattern, not verbatim project code.
from pathlib import Path
from uuid import uuid4

import aiosqlite
from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, UploadFile

# current_user resolves the session to a user id; run_pipeline is the orchestrator.
router = APIRouter(prefix="/api")
UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)
ALLOWED_SUFFIXES = {".wav", ".mp3", ".m4a", ".ogg", ".flac"}
MAX_BYTES = 100 * 1024 * 1024


@router.post("/audio/upload")
async def upload_audio(
    background: BackgroundTasks,
    file: UploadFile = File(...),
    title: str = Form(""),
    user_id: int = Depends(current_user),
):
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in ALLOWED_SUFFIXES:
        raise HTTPException(status_code=400, detail="unsupported audio format")

    stored_name = f"{uuid4().hex}{suffix}"
    target = UPLOAD_DIR / stored_name
    size = 0
    with target.open("wb") as output:
        while chunk := await file.read(1024 * 1024):
            size += len(chunk)
            if size > MAX_BYTES:
                target.unlink(missing_ok=True)
                raise HTTPException(status_code=413, detail="audio file too large")
            output.write(chunk)

    async with aiosqlite.connect("audio_intelligence.db") as db:
        cursor = await db.execute(
            "INSERT INTO audio_records (user_id, filename, stored_path, title) "
            "VALUES (?, ?, ?, ?)",
            (user_id, file.filename, str(target), title.strip()),
        )
        audio_id = cursor.lastrowid
        cursor = await db.execute(
            "INSERT INTO jobs (audio_id, user_id, status) "
            "VALUES (?, ?, 'queued')",
            (audio_id, user_id),
        )
        job_id = cursor.lastrowid
        await db.commit()

    background.add_task(run_pipeline, job_id, str(target))
    return {"audio_id": audio_id, "job_id": job_id, "status": "queued"}
```

The listing shows the important boundary: the request finishes after the job is recorded, and the long-running work is delegated. The `BackgroundTasks` mechanism is adequate for a single-process prototype, but it does not survive a process restart and it does not coordinate work across multiple workers. Those constraints are recorded in Chapter 12.

## A2.4 Preprocessing and Acoustic Feature Extraction

Preprocessing has two responsibilities. First, it decodes heterogeneous input into a normalized WAV file. Second, it extracts the acoustic descriptors that appear in the report and contribute to the risk assessment. The documented decoding chain is FFmpeg, then soundfile, then librosa, then pydub.

```python
# Illustrative pattern, not verbatim project code.
import subprocess
from pathlib import Path

import librosa
import numpy as np
import soundfile as sf
from pydub import AudioSegment


def decode_audio(source: Path, workdir: Path) -> Path:
    target = workdir / "normalized.wav"

    try:
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(source), "-ac", "1", "-ar", "16000", str(target)],
            check=True,
            capture_output=True,
        )
        return target
    except (OSError, subprocess.CalledProcessError):
        pass

    try:
        samples, sample_rate = sf.read(source, always_2d=False)
        sf.write(target, samples, sample_rate)
        return target
    except Exception:
        pass

    try:
        samples, sample_rate = librosa.load(source, sr=None, mono=True)
        sf.write(target, samples, sample_rate)
        return target
    except Exception:
        audio = AudioSegment.from_file(source)
        audio.set_channels(1).export(target, format="wav")
        return target


def acoustic_features(path: Path) -> dict:
    samples, sample_rate = librosa.load(path, sr=22050, mono=True)
    tempo, _ = librosa.beat.beat_track(y=samples, sr=sample_rate)
    tempo_value = float(np.asarray(tempo).reshape(-1)[0])
    harmonic, percussive = librosa.effects.hpss(samples)
    centroid = float(librosa.feature.spectral_centroid(y=samples, sr=sample_rate).mean())
    rms = float(librosa.feature.rms(y=samples).mean())
    harmonic_ratio = float(
        np.sum(harmonic ** 2) / (np.sum(samples ** 2) + 1e-9)
    )

    spectrum = np.abs(np.fft.rfft(samples))
    frequencies = np.fft.rfftfreq(len(samples), d=1.0 / sample_rate)
    edges = [0, 250, 500, 2000, 4000, 8000, sample_rate / 2]
    band_energy = []
    for low, high in zip(edges[:-1], edges[1:]):
        mask = (frequencies >= low) & (frequencies < high)
        band_energy.append(float(spectrum[mask].sum()))

    return {
        "bpm": round(tempo_value, 2),
        "spectral_centroid": round(centroid, 2),
        "rms": round(rms, 6),
        "harmonic_ratio": round(harmonic_ratio, 4),
        "percussive_ratio": round(1.0 - harmonic_ratio, 4),
        "band_energy": [round(value, 2) for value in band_energy],
    }
```

The fallback chain is pragmatic rather than exhaustive. A file can still fail all four paths, and a decoder can succeed while producing an unusable signal. The listing also shows that the normalized file is written at 16 kHz for the speech and audio models, while the feature extractor reloads at 22.05 kHz for music-oriented analysis. The exact sample rates in the project may differ; the pattern illustrates why resampling is explicit.

## A2.5 Speech Recognition and Transcript Filtering

The documented speech model is OpenAI Whisper with the `whisper-base` variant. The pipeline transcribes the normalized audio and then filters common failure patterns such as repeated phrases and text produced in silence. The listing uses `condition_on_previous_text=False` to reduce repetition drift and applies a small post-filter.

```python
# Illustrative pattern, not verbatim project code.
from pathlib import Path

import whisper

_MODEL = None


def get_model():
    global _MODEL
    if _MODEL is None:
        _MODEL = whisper.load_model("base")
    return _MODEL


def clean_text(text: str) -> str:
    text = " ".join(text.split())
    if not text:
        return ""
    tokens = text.split()
    if len(tokens) >= 4 and len(set(tokens)) == 1:
        return ""
    collapsed = []
    for token in tokens:
        if len(collapsed) >= 3 and collapsed[-1] == collapsed[-2] == collapsed[-3] == token:
            continue
        collapsed.append(token)
    return " ".join(collapsed)


def transcribe(path: Path) -> dict:
    result = get_model().transcribe(
        str(path),
        fp16=False,
        condition_on_previous_text=False,
    )
    segments = []
    for segment in result.get("segments", []):
        text = clean_text(segment.get("text", ""))
        if not text:
            continue
        segments.append(
            {
                "start": round(float(segment["start"]), 2),
                "end": round(float(segment["end"]), 2),
                "text": text,
            }
        )
    transcript = " ".join(segment["text"] for segment in segments)
    return {"text": transcript, "segments": segments}
```

The filter is intentionally conservative. It removes an entire segment only when every token is identical, and it collapses long runs of a repeated token. It cannot detect a fluent hallucination, which is why the report presents the transcript as a reviewable model output rather than as a verified record. The documentation also records an AssemblyAI fallback; that path would return a different segment structure and would need a small adapter.

## A2.6 Speaker Analysis

Speaker analysis estimates the number of speakers and assigns time ranges. The documented approach uses MFCC features, agglomerative clustering, and silhouette analysis. The listing clusters short frames, selects the cluster count with the best silhouette score, and merges consecutive frames with the same label into segments.

```python
# Illustrative pattern, not verbatim project code.
from pathlib import Path

import librosa
import numpy as np
from sklearn.cluster import AgglomerativeClustering
from sklearn.metrics import silhouette_score


def speaker_segments(path: Path, min_speakers: int = 1, max_speakers: int = 6) -> dict:
    samples, sample_rate = librosa.load(path, sr=16000, mono=True)
    hop_length = 160
    mfcc = librosa.feature.mfcc(
        y=samples, sr=sample_rate, n_mfcc=20, hop_length=hop_length
    )
    features = mfcc.T
    features = (features - features.mean(axis=0)) / (features.std(axis=0) + 1e-9)

    best_score = -1.0
    best_labels = None
    best_count = 1
    for count in range(min_speakers, max_speakers + 1):
        if len(features) <= count:
            break
        labels = AgglomerativeClustering(
            n_clusters=count, metric="euclidean", linkage="ward"
        ).fit_predict(features)
        score = silhouette_score(features, labels, metric="euclidean")
        if score > best_score:
            best_score = score
            best_labels = labels
            best_count = count

    if best_labels is None:
        best_labels = np.zeros(len(features), dtype=int)
        best_score = 0.0

    times = librosa.frames_to_time(
        np.arange(len(best_labels)), sr=sample_rate, hop_length=hop_length
    )
    segments = []
    start = 0
    for index in range(1, len(best_labels) + 1):
        if index == len(best_labels) or best_labels[index] != best_labels[start]:
            segments.append(
                {
                    "speaker": f"Speaker {int(best_labels[start]) + 1}",
                    "start": round(float(times[start]), 2),
                    "end": round(float(times[index - 1]), 2),
                }
            )
            start = index

    return {
        "speaker_count": best_count,
        "silhouette": round(float(best_score), 4),
        "segments": segments,
    }
```

Frame-level clustering is a simplification. Real conversation contains pauses, overlapping speech, and short interjections that can distort the estimate. A production system would cluster longer embeddings, smooth the labels, and merge very short segments. The report presents the speaker count as an estimate, not as a ground truth.

## A2.7 Sound Event Detection with the Audio Spectrogram Transformer

The documented sound event model is `ast-finetuned-audioset-10-10-0.4593`, trained on the 527 AudioSet categories. The pipeline performs full-audio classification and sliding-window classification. The window is approximately two seconds and the hop is approximately one second.

```python
# Illustrative pattern, not verbatim project code.
from pathlib import Path

import librosa
import numpy as np
import torch
from transformers import AutoFeatureExtractor, AutoModelForAudioClassification

MODEL_ID = "MIT/ast-finetuned-audioset-10-10-0.4593"
extractor = AutoFeatureExtractor.from_pretrained(MODEL_ID)
model = AutoModelForAudioClassification.from_pretrained(MODEL_ID)
model.eval()


def classify_window(samples: np.ndarray, sample_rate: int = 16000, top_k: int = 8) -> list:
    inputs = extractor(samples, sampling_rate=sample_rate, return_tensors="pt")
    with torch.no_grad():
        logits = model(**inputs).logits[0]
    probabilities = torch.sigmoid(logits)
    values, indices = torch.topk(probabilities, k=top_k)
    return [
        {
            "label": model.config.id2label[int(index)],
            "score": round(float(value), 4),
        }
        for value, index in zip(values, indices)
    ]


def sliding_events(path: Path, window: float = 2.0, hop: float = 1.0) -> list:
    samples, sample_rate = librosa.load(path, sr=16000, mono=True)
    window_samples = int(window * sample_rate)
    hop_samples = int(hop * sample_rate)
    events = []

    for start in range(0, max(1, len(samples) - window_samples + 1), hop_samples):
        chunk = samples[start : start + window_samples]
        if len(chunk) < window_samples:
            chunk = np.pad(chunk, (0, window_samples - len(chunk)))
        for prediction in classify_window(chunk, sample_rate):
            if prediction["score"] < 0.10:
                continue
            events.append(
                {
                    **prediction,
                    "start": round(start / sample_rate, 2),
                    "end": round((start + window_samples) / sample_rate, 2),
                }
            )
    return events
```

The listing uses a sigmoid because AudioSet classification is multi-label: several sounds can be present at once. The threshold is illustrative and would need calibration. The output is evidence, not a decision. A scream, a siren, or a glass break in a film or a song can produce the same label as a real incident, which is why the contextual and risk stages combine the label with the transcript, the acoustic features, and the music analysis.

## A2.8 Music Analysis

The music module describes tempo, key, chroma, and a genre heuristic. It uses harmonic–percussive source separation so that tempo estimation is less affected by sustained harmonic content. The genre label is a heuristic, not a trained classifier.

```python
# Illustrative pattern, not verbatim project code.
from pathlib import Path

import librosa
import numpy as np

KEY_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
MAJOR_PROFILE = np.array(
    [6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88]
)
MINOR_PROFILE = np.array(
    [6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17]
)


def _best_rotation(profile: np.ndarray, template: np.ndarray) -> tuple[int, float]:
    scores = [
        float(np.corrcoef(profile, np.roll(template, index))[0, 1])
        for index in range(12)
    ]
    index = int(np.argmax(scores))
    return index, scores[index]


def analyze_music(path: Path) -> dict:
    samples, sample_rate = librosa.load(path, sr=22050, mono=True)
    harmonic, percussive = librosa.effects.hpss(samples)
    tempo, _ = librosa.beat.beat_track(y=percussive, sr=sample_rate)
    chroma = librosa.feature.chroma_cqt(y=harmonic, sr=sample_rate)
    profile = chroma.mean(axis=1)

    major_index, major_score = _best_rotation(profile, MAJOR_PROFILE)
    minor_index, minor_score = _best_rotation(profile, MINOR_PROFILE)
    if major_score >= minor_score:
        key = f"{KEY_NAMES[major_index]} major"
        key_score = major_score
    else:
        key = f"{KEY_NAMES[minor_index]} minor"
        key_score = minor_score

    bpm = float(np.asarray(tempo).reshape(-1)[0])
    if bpm < 70:
        genre = "ballad or ambient"
    elif bpm < 100:
        genre = "downtempo"
    elif bpm < 130:
        genre = "pop or rock"
    else:
        genre = "dance or electronic"

    harmonic_energy = float(np.sum(harmonic ** 2))
    percussive_energy = float(np.sum(percussive ** 2))
    total_energy = harmonic_energy + percussive_energy + 1e-9

    return {
        "bpm": round(bpm, 2),
        "key": key,
        "key_confidence": round(float(key_score), 4),
        "genre_heuristic": genre,
        "harmonic_ratio": round(harmonic_energy / total_energy, 4),
        "chroma_mean": [round(float(value), 4) for value in profile],
    }
```

The key profiles are the Krumhansl–Kessler profiles commonly used in key estimation. Correlation against rotated profiles is a simple approach; it can be confused by modal music, modulation, and strong percussion. The genre field is explicitly named a heuristic so that the report does not present it as a model prediction.

## A2.9 Source Separation with HT-Demucs

The documented source separation model is HT-Demucs, with two-stem and four-stem modes. The separated files are written to the `/separated` resource path and referenced in the report.

```python
# Illustrative pattern, not verbatim project code.
from pathlib import Path

import torch
import torchaudio
from demucs.apply import apply_model
from demucs.pretrained import get_model

_MODEL = None


def get_separator():
    global _MODEL
    if _MODEL is None:
        _MODEL = get_model("htdemucs")
        _MODEL.eval()
    return _MODEL


def separate(path: Path, output_dir: Path, stems: int = 4) -> dict:
    separator = get_separator()
    output_dir.mkdir(parents=True, exist_ok=True)
    waveform, sample_rate = torchaudio.load(path)

    if waveform.shape[0] == 1:
        waveform = waveform.repeat(2, 1)
    if sample_rate != separator.samplerate:
        waveform = torchaudio.functional.resample(
            waveform, sample_rate, separator.samplerate
        )

    reference = waveform.mean(axis=0)
    normalized = (waveform - reference.mean()) / (reference.std() + 1e-8)

    with torch.no_grad():
        sources = apply_model(
            separator, normalized[None], device="cpu", split=True, overlap=0.25
        )[0]

    sources = sources * reference.std() + reference.mean()
    names = list(separator.sources)
    written = {}

    if stems == 2:
        vocal_index = names.index("vocals")
        vocals = sources[vocal_index]
        accompaniment = sources.sum(dim=0) - vocals
        outputs = {"vocals": vocals, "accompaniment": accompaniment}
    else:
        outputs = {name: sources[names.index(name)] for name in names}

    for name, tensor in outputs.items():
        target = output_dir / f"{path.stem}_{name}.wav"
        torchaudio.save(str(target), tensor.cpu(), separator.samplerate)
        written[name] = str(target)

    return {"stems": stems, "files": written, "sample_rate": separator.samplerate}
```

The listing is deliberately conservative about device selection. It uses the CPU, which is compatible with a small deployment but slow for long recordings. The exact device policy, chunking strategy, and output naming in the project are not documented, so the report does not assert them. Separation is also not guaranteed to improve transcription; it provides an additional view that the user can inspect.

## A2.10 Gemini Contextual Analysis

The contextual stage sends a structured summary of the analysis to Gemini 2.0 Flash and asks for a scene description, an interpretation of the sound events, an emergency assessment, and a concise summary. The response is requested as JSON so that it can be parsed into report fields. The prompt should instruct the model to distinguish observation from inference and to avoid claiming certainty.

```python
# Illustrative pattern, not verbatim project code.
import json
import os

from google import genai
from google.genai import types

client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

PROMPT = """You are assisting a decision-support audio analysis system.
Use only the evidence in the payload. Do not invent events, speakers, or causes.
Return a JSON object with the keys scene, sound_interpretation, emergency,
summary, and uncertainty. The emergency object must contain category,
likelihood (low, medium, or high), and rationale.
Payload:
{payload}
"""


def analyze_context(payload: dict) -> dict:
    prompt = PROMPT.format(
        payload=json.dumps(payload, ensure_ascii=False, indent=2)
    )
    response = client.models.generate_content(
        model="gemini-2.0-flash",
        contents=prompt,
        config=types.GenerateContentConfig(
            temperature=0.2,
            response_mime_type="application/json",
        ),
    )
    try:
        parsed = json.loads(response.text)
    except (TypeError, json.JSONDecodeError):
        return {
            "scene": "",
            "sound_interpretation": "",
            "emergency": None,
            "summary": (response.text or "").strip(),
            "uncertainty": "The model returned unstructured text.",
            "parse_error": True,
        }
    parsed.setdefault("uncertainty", "Not stated by the model.")
    return parsed
```

The pattern keeps the model's output separate from the deterministic risk score. Gemini provides context and interpretation; the risk stage combines that interpretation with the other signals and produces the final score. This separation is important because a language model can produce a plausible but unsupported narrative. The report should preserve the model's uncertainty statement and should not present the narrative as a verified fact.

## A2.11 Emergency Risk Scoring

The documented risk scale is 0–100 with four bands: PEACEFUL (0–20), INFO (21–40), WARNING (41–70), and CRITICAL (71–100). The assessment combines sound events, transcript cues, acoustic features, music presence, and the Gemini interpretation. The weights in the listing are illustrative; the project's exact weights are not documented, and they would need calibration and validation.

```python
# Illustrative pattern, not verbatim project code.
from dataclasses import dataclass, field

SEVERITY_BANDS = [
    (0, 20, "PEACEFUL"),
    (21, 40, "INFO"),
    (41, 70, "WARNING"),
    (71, 100, "CRITICAL"),
]


@dataclass
class Signals:
    emergency_events: list = field(default_factory=list)
    distress_keywords: list = field(default_factory=list)
    acoustic_energy: float = 0.0
    music_presence: float = 0.0
    gemini_risk: float | None = None
    gemini_category: str = "unknown"


def severity_for(score: int) -> str:
    for low, high, label in SEVERITY_BANDS:
        if low <= score <= high:
            return label
    return "CRITICAL"


def assess(signals: Signals) -> dict:
    score = 0.0
    factors = []
    evidence = []

    if signals.emergency_events:
        contribution = min(35.0, 12.0 + 5.0 * len(signals.emergency_events))
        score += contribution
        factors.append("emergency-related sound events were detected")
        evidence.extend(signals.emergency_events[:5])

    if signals.distress_keywords:
        contribution = min(20.0, 5.0 * len(signals.distress_keywords))
        score += contribution
        factors.append("the transcript contains distress-related language")
        evidence.extend(signals.distress_keywords[:5])

    if signals.gemini_risk is not None:
        contribution = max(0.0, min(30.0, 0.30 * signals.gemini_risk))
        score += contribution
        factors.append("the contextual model reported elevated concern")
        evidence.append(
            {
                "source": "Gemini",
                "category": signals.gemini_category,
                "risk": signals.gemini_risk,
            }
        )

    if signals.acoustic_energy > 0.12:
        score += 8.0
        factors.append("the recording has unusually high acoustic energy")

    if signals.music_presence > 0.5 and not signals.emergency_events:
        score -= 10.0
        factors.append("strong music presence may explain the acoustic energy")

    score = int(round(max(0.0, min(100.0, score))))
    severity = severity_for(score)
    response = {
        "PEACEFUL": "No action is required. The recording does not show elevated risk.",
        "INFO": "Review the report. The signals are weak or ambiguous.",
        "WARNING": "Review the evidence and consider contacting the responsible person.",
        "CRITICAL": "Treat the result as a possible emergency and follow the response plan.",
    }[severity]

    return {
        "risk_score": score,
        "severity": severity,
        "factors": factors,
        "evidence": evidence,
        "reasoning": (
            "The score combines sound events, transcript cues, acoustic energy, "
            "music presence, and contextual interpretation. It is decision support, "
            "not a certified emergency determination."
        ),
        "recommended_response": response,
    }
```

The clamp is essential: contributions can overlap, and a negative mitigation must not produce a negative score. The mapping function is exhaustive for the documented bands. The reasoning string is deliberately explicit about the limits of the assessment. A real system would also record the contribution of each signal, so that a reviewer can see why the score landed in a particular band. That per-signal breakdown is a recommended enhancement, not a documented feature.

## A2.12 Notification Dispatch

The notification module supports email through SMTP/Gmail, SMS through Twilio, and voice through Twilio Voice. It operates in simulation mode, which records the intended action without contacting a provider, or in live mode, which uses configured credentials and recipients. The listing makes the mode check the first decision in the dispatch path.

```python
# Illustrative pattern, not verbatim project code.
import smtplib
from email.message import EmailMessage

from twilio.rest import Client


def dispatch(event: dict, settings: dict) -> list:
    mode = settings.get("mode", "simulation")
    channels = settings.get("channels", ["email"])
    results = []

    for channel in channels:
        if mode == "simulation":
            results.append({"channel": channel, "status": "simulated"})
            continue
        try:
            if channel == "email":
                send_email(event, settings)
            elif channel == "sms":
                send_sms(event, settings)
            elif channel == "voice":
                send_voice(event, settings)
            else:
                raise ValueError(f"unknown channel: {channel}")
            results.append({"channel": channel, "status": "sent"})
        except Exception as exc:
            results.append(
                {
                    "channel": channel,
                    "status": "failed",
                    "error": str(exc)[:200],
                }
            )
    return results


def send_email(event: dict, settings: dict) -> None:
    message = EmailMessage()
    message["Subject"] = f"AudioMind {event['severity']} alert"
    message["From"] = settings["smtp_user"]
    message["To"] = ", ".join(settings["email_recipients"])
    message.set_content(
        f"Severity: {event['severity']}\n"
        f"Risk score: {event['risk_score']}\n"
        f"Category: {event.get('category', 'unknown')}\n\n"
        f"{event.get('summary', '')}\n"
    )
    with smtplib.SMTP_SSL(settings.get("smtp_host", "smtp.gmail.com"), 465) as server:
        server.login(settings["smtp_user"], settings["smtp_password"])
        server.send_message(message)


def send_sms(event: dict, settings: dict) -> None:
    client = Client(settings["twilio_sid"], settings["twilio_token"])
    body = (
        f"AudioMind {event['severity']} alert. "
        f"Risk {event['risk_score']}/100. {event.get('summary', '')}"
    )[:320]
    for recipient in settings["sms_recipients"]:
        client.messages.create(
            to=recipient,
            from_=settings["twilio_from"],
            body=body,
        )


def send_voice(event: dict, settings: dict) -> None:
    client = Client(settings["twilio_sid"], settings["twilio_token"])
    twiml = (
        "<Response><Say voice='alice'>"
        f"AudioMind alert. Severity {event['severity']}. "
        f"Risk score {event['risk_score']} out of 100."
        "</Say></Response>"
    )
    for recipient in settings["voice_recipients"]:
        client.calls.create(
            to=recipient,
            from_=settings["twilio_from"],
            twiml=twiml,
        )
```

The listing records a status per channel rather than a single success flag. That is important because one channel can fail while another succeeds. The error text is truncated so that a provider response cannot flood the event record. The system does not contact public emergency services, and the report does not describe the notification path as a substitute for an emergency call. Live delivery depends on provider credentials, recipient consent, and network availability; none of those dependencies is guaranteed by the application.

## A2.13 Frontend API Integration

The React frontend submits audio, receives a job identifier, and polls the job status until the analysis completes or fails. The following pattern uses `fetch` with credentials so that the session cookie is sent. It keeps the polling interval and the timeout explicit.

```javascript
// Illustrative pattern, not verbatim project code.
const API_BASE = import.meta.env.VITE_API_BASE ?? "http://localhost:8000/api";

export async function submitAudio(file, title = "") {
  const body = new FormData();
  body.append("file", file);
  body.append("title", title);

  const response = await fetch(`${API_BASE}/audio/upload`, {
    method: "POST",
    body,
    credentials: "include",
  });

  if (!response.ok) {
    throw new Error(`Upload failed with status ${response.status}`);
  }
  return response.json();
}

export async function waitForJob(jobId, onProgress, options = {}) {
  const interval = options.interval ?? 2000;
  const timeout = options.timeout ?? 10 * 60 * 1000;
  const started = Date.now();

  while (true) {
    const response = await fetch(`${API_BASE}/jobs/${jobId}`, {
      credentials: "include",
    });
    if (!response.ok) {
      throw new Error(`Job status failed with status ${response.status}`);
    }

    const job = await response.json();
    onProgress?.(job);

    if (job.status === "completed") {
      return job;
    }
    if (job.status === "failed") {
      throw new Error(job.error || "The analysis failed.");
    }
    if (Date.now() - started > timeout) {
      throw new Error("The analysis did not finish within the expected time.");
    }
    await new Promise((resolve) => setTimeout(resolve, interval));
  }
}
```

The polling loop is simple, but it has the documented costs: repeated requests, a fixed delay between updates, and no server push. A production version could use WebSockets or server-sent events. The frontend should also cancel the loop when the component unmounts, distinguish a network error from a failed job, and avoid showing a progress value that the backend does not actually provide. Those refinements are implementation guidance, not claims about the current code.

## A2.14 Summary

The twelve patterns in this appendix cover the core path from authentication to notification. They show the division of responsibility between the React client, the FastAPI boundary, the analysis services, the persistence layer, and the external providers. They also show where the system depends on assumptions that the report has treated as limitations: the single-process background job, the heuristic speaker count, the uncalibrated sound-event threshold, the heuristic genre label, the unvalidated risk weights, and the external notification providers.

Because the source tree was unavailable, the listings are illustrative rather than authoritative. They should be read as a technical explanation of the documented architecture, not as a reproduction of the submitted implementation. Any future code appendix should replace these patterns with reviewed excerpts from the actual repository, including the file path, the commit identifier, and the surrounding context for each excerpt.
