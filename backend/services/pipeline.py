"""Nine-stage analysis pipeline and report assembly."""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any

from ..config import Settings
from ..db import Database, dump_json, load_json
from . import audio, context, music, notifications, risk, separation, sound_events, speakers, speech


class Pipeline:
    def __init__(self, settings: Settings, db: Database):
        self.settings = settings
        self.db = db

    async def _update_job(
        self,
        job_id: int,
        *,
        status: str | None = None,
        stage: str | None = None,
        progress: int | None = None,
        error: str | None = None,
        warnings: list[str] | None = None,
    ) -> None:
        fields: list[str] = []
        values: list[Any] = []
        if status is not None:
            fields.append("status = ?")
            values.append(status)
        if stage is not None:
            fields.append("stage = ?")
            values.append(stage)
        if progress is not None:
            fields.append("progress = ?")
            values.append(progress)
        if error is not None:
            fields.append("error = ?")
            values.append(error)
        if warnings is not None:
            fields.append("warnings_json = ?")
            values.append(dump_json(warnings))
        if status == "processing" and stage == "preprocessing":
            fields.append("started_at = ?")
            values.append(time.time())
        if status in {"completed", "failed"}:
            fields.append("completed_at = ?")
            values.append(time.time())
        if not fields:
            return
        values.append(job_id)
        await self.db.execute(f"UPDATE jobs SET {', '.join(fields)} WHERE id = ?", values)

    async def _settings_for(self, user_id: int) -> dict[str, Any]:
        row = await self.db.fetchone("SELECT * FROM user_settings WHERE user_id = ?", (user_id,))
        if row:
            return row
        now = time.time()
        await self.db.execute(
            """
            INSERT INTO user_settings (user_id, notification_mode, email_enabled, sms_enabled,
                voice_enabled, email_recipient, sms_recipient, voice_recipient,
                auto_notify_severity, theme, created_at, updated_at)
            VALUES (?, 'simulation', 1, 0, 0, '', '', '', 'WARNING', 'dark', ?, ?)
            """,
            (user_id, now, now),
        )
        return await self.db.fetchone("SELECT * FROM user_settings WHERE user_id = ?", (user_id,)) or {}

    async def run(self, job_id: int) -> None:
        job = await self.db.fetchone(
            """
            SELECT j.*, a.stored_path, a.filename, a.title, a.duration_seconds
            FROM jobs j JOIN audio_records a ON a.id = j.audio_id
            WHERE j.id = ?
            """,
            (job_id,),
        )
        if not job:
            return
        warnings: list[str] = []
        engines: dict[str, str] = {}
        await self._update_job(job_id, status="processing", stage="preprocessing", progress=5, error="")

        # Stage 1: decode, normalize, and extract acoustic features.
        try:
            source_path = Path(job["stored_path"])
            samples, sample_rate = audio.read_audio(
                source_path,
                target_sample_rate=audio.TARGET_SAMPLE_RATE,
                max_seconds=self.settings.max_analysis_seconds,
            )
            normalized_path = self.settings.normalized_dir / f"job_{job_id}.wav"
            audio.write_wav(normalized_path, samples, sample_rate)
            acoustic = audio.extract_features(samples, sample_rate)
            engines["preprocessing"] = acoustic.get("engine", "numpy-dsp")
        except Exception as exc:  # noqa: BLE001
            message = f"Preprocessing failed: {type(exc).__name__}: {exc}"
            await self._update_job(job_id, status="failed", stage="preprocessing", progress=0, error=message)
            return

        # Stage 2: speech recognition.
        try:
            transcription = speech.transcribe(normalized_path, self.settings)
        except Exception as exc:  # noqa: BLE001
            transcription = {
                "text": "",
                "segments": [],
                "language": "unknown",
                "engine": "unavailable",
                "warnings": [f"Speech recognition failed: {type(exc).__name__}: {exc}"],
            }
        warnings.extend(transcription.get("warnings", []))
        engines["speech_recognition"] = transcription.get("engine", "unavailable")
        await self._update_job(job_id, stage="speech_recognition", progress=28)

        # Stage 3: speaker analysis.
        try:
            speaker_result = speakers.analyze(samples, sample_rate)
        except Exception as exc:  # noqa: BLE001
            speaker_result = {
                "count": 0,
                "segments": [],
                "engine": "unavailable",
                "method": "unavailable",
                "speech_ratio": 0.0,
                "warnings": [f"Speaker analysis failed: {type(exc).__name__}: {exc}"],
            }
        warnings.extend(speaker_result.get("warnings", []))
        engines["speaker_analysis"] = speaker_result.get("engine", "unavailable")
        await self._update_job(job_id, stage="speaker_analysis", progress=40)

        # Stage 4: sound event classification.
        try:
            sound_result = sound_events.classify(
                str(normalized_path), self.settings, acoustic["duration_seconds"]
            )
        except Exception as exc:  # noqa: BLE001
            sound_result = {
                "events": [],
                "top_labels": [],
                "engine": "unavailable",
                "warnings": [f"Sound event detection failed: {type(exc).__name__}: {exc}"],
            }
        warnings.extend(sound_result.get("warnings", []))
        engines["sound_events"] = sound_result.get("engine", "unavailable")
        await self._update_job(job_id, stage="sound_events", progress=52)

        # Stage 5: music analysis.
        try:
            music_result = music.analyze(
                str(normalized_path), samples, sample_rate, self.settings
            )
        except Exception as exc:  # noqa: BLE001
            music_result = {
                "is_music": False,
                "bpm": 0,
                "key": "Unknown",
                "mode": "unknown",
                "genre": "Speech / non-musical",
                "description": "Music analysis was unavailable.",
                "engine": "unavailable",
                "warnings": [f"Music analysis failed: {type(exc).__name__}: {exc}"],
            }
        warnings.extend(music_result.get("warnings", []))
        engines["music_analysis"] = music_result.get("engine", "unavailable")
        await self._update_job(job_id, stage="music_analysis", progress=62)

        # Stage 6: source separation.
        try:
            source_result = separation.separate(
                job_id,
                str(normalized_path),
                samples,
                sample_rate,
                self.settings,
                self.settings.separated_dir,
            )
        except Exception as exc:  # noqa: BLE001
            source_result = {
                "mode": "none",
                "engine": "unavailable",
                "stems": [],
                "note": f"Source separation failed: {type(exc).__name__}: {exc}",
                "warnings": [f"Source separation failed: {type(exc).__name__}: {exc}"],
            }
        warnings.extend(source_result.get("warnings", []))
        engines["source_separation"] = source_result.get("engine", "unavailable")
        await self._update_job(job_id, stage="source_separation", progress=72)

        # Stage 7: contextual interpretation.
        try:
            context_result = context.analyze(
                transcription.get("text", ""),
                speaker_result,
                sound_result,
                music_result,
                acoustic,
                source_result,
                self.settings,
            )
        except Exception as exc:  # noqa: BLE001
            context_result = {
                "scene_description": "Contextual interpretation was unavailable.",
                "sound_interpretation": "",
                "emergency_assessment": {"level": "none", "explanation": ""},
                "summary": "Context unavailable.",
                "notable_observations": [],
                "engine": "unavailable",
                "warnings": [f"Context analysis failed: {type(exc).__name__}: {exc}"],
            }
        warnings.extend(context_result.get("warnings", []))
        engines["context"] = context_result.get("engine", "unavailable")
        await self._update_job(job_id, stage="context", progress=82)

        # Stage 8: risk assessment.
        user_settings = await self._settings_for(int(job["user_id"]))
        try:
            risk_result = risk.assess(
                acoustic,
                transcription.get("text", ""),
                speaker_result,
                sound_result,
                music_result,
                context_result,
                str(user_settings.get("auto_notify_severity", "WARNING")),
            )
        except Exception as exc:  # noqa: BLE001
            risk_result = {
                "score": 0,
                "severity": "PEACEFUL",
                "category": "General",
                "risk_factors": [],
                "evidence": [],
                "reasoning": f"Risk assessment failed: {type(exc).__name__}: {exc}",
                "recommended_response": "Review the report manually.",
                "should_notify": False,
                "notify_threshold": "WARNING",
                "signal_scores": {},
            }
        engines["risk_assessment"] = "rules"
        await self._update_job(job_id, stage="risk_assessment", progress=90)

        # Persist the analysis result before creating the emergency event.
        result_id = await self.db.execute(
            """
            INSERT INTO analysis_results (job_id, transcript, language, speech_segments_json,
                speakers_json, sound_events_json, music_json, acoustic_json, sources_json,
                context_json, risk_json, warnings_json, engine_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                job_id,
                transcription.get("text", ""),
                transcription.get("language", "unknown"),
                dump_json(transcription.get("segments", [])),
                dump_json(speaker_result),
                dump_json(sound_result),
                dump_json(music_result),
                dump_json(acoustic),
                dump_json(source_result),
                dump_json(context_result),
                dump_json(risk_result),
                dump_json(warnings),
                dump_json(engines),
                time.time(),
            ),
        )

        # Stage 9: notification dispatch, only when the assessment warrants it.
        notification_result: dict[str, Any] = {
            "mode": user_settings.get("notification_mode", "simulation"),
            "status": "not_required",
            "channels": [],
            "log": [],
        }
        if risk_result.get("should_notify"):
            analysis_payload = {
                "context": context_result,
                "acoustic": acoustic,
                "transcript": transcription.get("text", ""),
            }
            event_payload = {
                "severity": risk_result.get("severity"),
                "category": risk_result.get("category"),
                "score": risk_result.get("score"),
                "reasoning": risk_result.get("reasoning"),
                "recommended_response": risk_result.get("recommended_response"),
            }
            try:
                notification_result = notifications.dispatch(
                    self.settings,
                    user_settings,
                    event_payload,
                    analysis_payload,
                )
            except Exception as exc:  # noqa: BLE001
                notification_result = {
                    "mode": user_settings.get("notification_mode", "simulation"),
                    "status": "failed",
                    "channels": [],
                    "log": [
                        {
                            "channel": "dispatch",
                            "status": "failed",
                            "detail": f"{type(exc).__name__}: {exc}",
                        }
                    ],
                }
            engines["notification"] = notification_result.get("mode", "simulation")
        await self._update_job(job_id, stage="notification", progress=96)

        now = time.time()
        await self.db.execute(
            """
            INSERT INTO emergency_events (result_id, job_id, user_id, risk_score, severity,
                category, factors_json, evidence_json, reasoning, recommended_response,
                notification_mode, notification_status, notification_log_json,
                acknowledged, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
            """,
            (
                result_id,
                job_id,
                int(job["user_id"]),
                int(risk_result.get("score", 0)),
                risk_result.get("severity", "PEACEFUL"),
                risk_result.get("category", "General"),
                dump_json(risk_result.get("risk_factors", [])),
                dump_json(risk_result.get("evidence", [])),
                risk_result.get("reasoning", ""),
                risk_result.get("recommended_response", ""),
                notification_result.get("mode", "simulation"),
                notification_result.get("status", "not_required"),
                dump_json(notification_result.get("log", [])),
                now,
                now,
            ),
        )

        await self._update_job(
            job_id,
            status="completed",
            stage="completed",
            progress=100,
            warnings=warnings,
        )

    async def build_report(self, job_id: int, user_id: int) -> dict[str, Any] | None:
        job = await self.db.fetchone(
            """
            SELECT j.*, a.filename, a.title, a.source, a.mime_type, a.size_bytes,
                   a.duration_seconds, a.created_at AS audio_created_at
            FROM jobs j JOIN audio_records a ON a.id = j.audio_id
            WHERE j.id = ? AND j.user_id = ?
            """,
            (job_id, user_id),
        )
        if not job:
            return None
        result = await self.db.fetchone(
            "SELECT * FROM analysis_results WHERE job_id = ?", (job_id,)
        )
        event = await self.db.fetchone(
            "SELECT * FROM emergency_events WHERE job_id = ? ORDER BY id DESC LIMIT 1",
            (job_id,),
        )
        if not result:
            return {
                "job": self._public_job(job),
                "analysis": None,
                "emergency": None,
                "status": job["status"],
            }
        analysis = {
            "id": result["id"],
            "transcript": result["transcript"],
            "language": result["language"],
            "speech_segments": load_json(result["speech_segments_json"], []),
            "speakers": load_json(result["speakers_json"], {}),
            "sound_events": load_json(result["sound_events_json"], {}),
            "music": load_json(result["music_json"], {}),
            "acoustic": load_json(result["acoustic_json"], {}),
            "sources": load_json(result["sources_json"], {}),
            "context": load_json(result["context_json"], {}),
            "risk": load_json(result["risk_json"], {}),
            "warnings": load_json(result["warnings_json"], []),
            "engines": load_json(result["engine_json"], {}),
            "created_at": result["created_at"],
        }
        return {
            "job": self._public_job(job),
            "audio": {
                "filename": job["filename"],
                "title": job["title"],
                "source": job["source"],
                "mime_type": job["mime_type"],
                "size_bytes": job["size_bytes"],
                "duration_seconds": job["duration_seconds"],
                "created_at": job["audio_created_at"],
                "url": f"/api/audio/{job['audio_id']}/file",
                "waveform_url": f"/api/audio/{job['audio_id']}/waveform",
            },
            "analysis": analysis,
            "emergency": self._public_event(event) if event else None,
            "status": job["status"],
        }

    @staticmethod
    def _public_job(job: dict[str, Any]) -> dict[str, Any]:
        return {
            "id": job["id"],
            "audio_id": job["audio_id"],
            "status": job["status"],
            "stage": job["stage"],
            "progress": job["progress"],
            "error": job["error"],
            "warnings": load_json(job.get("warnings_json"), []),
            "created_at": job["created_at"],
            "started_at": job.get("started_at"),
            "completed_at": job.get("completed_at"),
        }

    @staticmethod
    def _public_event(event: dict[str, Any]) -> dict[str, Any]:
        return {
            "id": event["id"],
            "result_id": event["result_id"],
            "job_id": event["job_id"],
            "score": event["risk_score"],
            "severity": event["severity"],
            "category": event["category"],
            "risk_factors": load_json(event["factors_json"], []),
            "evidence": load_json(event["evidence_json"], []),
            "reasoning": event["reasoning"],
            "recommended_response": event["recommended_response"],
            "notification_mode": event["notification_mode"],
            "notification_status": event["notification_status"],
            "notification_log": load_json(event["notification_log_json"], []),
            "acknowledged": bool(event["acknowledged"]),
            "created_at": event["created_at"],
            "updated_at": event["updated_at"],
        }
