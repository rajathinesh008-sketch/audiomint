# AudioMind

AudioMind is a runnable academic prototype for **context-aware audio intelligence and explainable emergency detection**. A recording is analysed by a nine-stage pipeline that produces a transcript, speaker segments, sound events, music/tonal analysis, separated stems, an acoustic profile, a contextual interpretation, and an explainable risk assessment. The result is presented as a web report with CSV/JSON export and optional email/SMS/voice notification dispatch.

The application is a **decision-support prototype**. It is not a certified emergency service, and every assessment must be verified by a human reviewer.

---

## What is implemented

| Area | Implementation |
| --- | --- |
| Backend | FastAPI + aiosqlite, PBKDF2 password hashing, bearer/cookie sessions, seven-table SQLite schema |
| Audio input | Upload (WAV/MP3/M4A/AAC/OGG/FLAC/WebM/MP4) or browser recording; 100 MB default limit |
| Pipeline | Preprocessing → speech → speakers → sound events → music → source separation → context → risk → notification |
| Speech | Optional faster-whisper / OpenAI Whisper / AssemblyAI; honest empty transcript when no engine is installed |
| Sound events | Optional Audio Spectrogram Transformer; deterministic DSP fallback with 2 s windows |
| Music | Optional librosa; NumPy chroma, tempo, key, and genre fallback |
| Separation | Optional HT-Demucs; deterministic 4-stem/2-stem filter fallback |
| Context | Optional Gemini API; deterministic local contextual fallback |
| Risk | Transparent weighted evidence, severity bands, category routing, recommended response |
| Notifications | Simulation by default; live SMTP and Twilio paths fail loudly when unconfigured |
| Frontend | React 19 + Vite 8 single-page workspace, report view, history, settings, recorder, responsive dark UI |
| Tests | 52 backend tests (pytest) and 6 frontend tests (Vitest) |
| Report | Editable Markdown sources plus a build script for DOCX/PDF/Markdown |

---

## Repository layout

```
auto/
├─ backend/
│  ├─ main.py                 FastAPI application and routes
│  ├─ config.py               environment-driven settings
│  ├─ db.py                   SQLite schema, migrations, async access
│  ├─ security.py             password, session, and OTP helpers
│  ├─ models.py               Pydantic request models
│  ├─ deps.py                 authentication dependencies
│  └─ services/
│     ├─ pipeline.py          nine-stage orchestration and report assembly
│     ├─ audio.py             decoding, resampling, features, MFCC, waveform
│     ├─ speech.py            ASR integrations and transcript cleaning
│     ├─ speakers.py          MFCC clustering and speaker segments
│     ├─ sound_events.py      AST integration and DSP classifier
│     ├─ music.py             librosa integration and NumPy fallback
│     ├─ separation.py        Demucs integration and filter fallback
│     ├─ context.py           Gemini integration and local interpretation
│     ├─ risk.py              explainable scoring and severity bands
│     ├─ notifications.py     SMTP, Twilio, and simulation dispatch
│     └─ signals.py           shared distress-language cues
├─ frontend/
│  ├─ src/                    React application
│  └─ dist/                   production build served by FastAPI
├─ scripts/
│  ├─ seed_demo.py            reproducible demo account and three analyses
│  ├─ capture_screenshots.py  Playwright screenshots for the report
│  ├─ run_backend.ps1
│  ├─ run_frontend.ps1
│  └─ run_tests.ps1
├─ tests/                     pytest suite
├─ report_src/                report chapters, images, build/verify scripts
├─ requirements.txt           runtime dependencies
├─ requirements-dev.txt       test and screenshot dependencies
├─ requirements-ai.txt        optional heavy model dependencies
├─ .env.example               documented environment variables
└─ AudioMind_Project_Report.* built report artifacts
```

---

## Quick start

### 1. Python environment

Python 3.11 or newer is recommended. The project was verified with Python 3.14 on Windows.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip install -r requirements-dev.txt
```

### 2. Configuration

```powershell
Copy-Item .env.example .env
```

The defaults are safe: notifications run in **simulation** mode and the AI pipeline uses **heuristic** mode. Edit `.env` only if you have real credentials or local model weights.

### 3. Run the backend

```powershell
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```

Open <http://127.0.0.1:8000>. If `frontend/dist` exists, FastAPI serves the built SPA; otherwise the root returns a small JSON service notice.

### 4. Run the frontend in development

```powershell
cd frontend
npm install
npm run dev
```

Vite runs at <http://127.0.0.1:5173> and proxies `/api`, `/uploads`, and `/separated` to the backend.

### 5. Build the frontend for single-server use

```powershell
cd frontend
npm run build
cd ..
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

The built files in `frontend/dist` are then served by FastAPI, including SPA fallback routes.

### 6. Seed the demo workspace

```powershell
python scripts/seed_demo.py --force
```

This creates the account **`demo` / `Demo1234`** and runs the real pipeline on three synthetic recordings:

1. a siren/alarm/scream/crash sequence (WARNING),
2. quiet room tone (PEACEFUL),
3. a tonal chord progression (INFO).

The demo transcript is intentionally empty because no ASR engine is installed. The UI displays that honestly instead of inventing speech.

---

## Tests

Backend:

```powershell
python -m pytest -q
```

Frontend:

```powershell
cd frontend
npm test
```

The backend suite uses isolated temporary databases and directories. It covers registration/login/logout, password reset, profile and settings, upload validation, the full pipeline, waveform and stem downloads, history, CSV/JSON export, authorization boundaries, risk bands, context fallbacks, speech fallbacks, separation, and notification dispatch including an offline SMTP double. No network access or model download is required.

Current verified result:

```
52 passed, 1 warning
6 passed (Vitest)
```

The warning is Starlette's deprecation notice about its `httpx` test client, not an application failure.

---

## Configuration reference

All settings are read from environment variables. See `.env.example` for the complete list.

| Variable | Default | Purpose |
| --- | --- | --- |
| `AUDIOMIND_DB` | `audio_intelligence.db` | SQLite database path |
| `AUDIOMIND_UPLOAD_DIR` | `uploads` | Original and normalised audio |
| `AUDIOMIND_SEPARATED_DIR` | `separated` | Generated stems |
| `AUDIOMIND_FRONTEND_DIST` | `frontend/dist` | Built SPA directory |
| `AUDIOMIND_DEMO` | `false` | Shows reset codes in development |
| `AUDIOMIND_AI_MODE` | `auto` | `auto`, `heuristic`, or `real` |
| `AUDIOMIND_NOTIFICATION_MODE` | `simulation` | `simulation` or `live` |
| `GEMINI_API_KEY` | empty | Enables Gemini contextual interpretation |
| `ASSEMBLYAI_API_KEY` | empty | Enables AssemblyAI speech recognition |
| `SMTP_*` | empty | Live email delivery |
| `TWILIO_*` | empty | Live SMS and voice delivery |
| `AUDIOMIND_OTP_DEBUG` | `false` | Returns reset codes in the API response |

### AI modes

- **`heuristic`** — never imports or downloads a model. Speech returns an empty transcript with a warning; sound, music, separation, and context use deterministic DSP/rules. This is the mode used by the test suite and the demo.
- **`auto`** — tries the real model or API first and falls back to the heuristic path with a recorded warning.
- **`real`** — same attempt order as `auto`; intended for deployments where the optional dependencies are installed.

Every stage records the engine that actually ran in `analysis.engines`, so the report never claims a model was used when it was not.

### Notification modes

- **Simulation** (default) — builds the message and records a `simulated` delivery entry without opening SMTP or Twilio connections.
- **Live** — requires credentials. Missing credentials, authentication errors, and provider failures are recorded as `failed` with the provider error; the application never reports a false success.

---

## API overview

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/api/health` | Service status and active modes |
| `POST` | `/api/auth/register` | Create an account and session |
| `POST` | `/api/auth/login` | Sign in |
| `POST` | `/api/auth/logout` | Revoke the current session |
| `GET` | `/api/auth/me` | Current user |
| `POST` | `/api/auth/password-reset/request` | Issue a one-time reset code |
| `POST` | `/api/auth/password-reset/verify` | Set a new password |
| `GET/PUT` | `/api/profile` | Read or update the profile |
| `POST` | `/api/profile/password` | Change the password |
| `GET/PUT` | `/api/settings` | Notification and theme settings |
| `POST` | `/api/audio/upload` | Upload a recording and queue analysis |
| `POST` | `/api/audio/record` | Upload a browser recording |
| `GET` | `/api/audio/{id}` | Audio metadata |
| `GET` | `/api/audio/{id}/file` | Original audio download |
| `GET` | `/api/audio/{id}/waveform` | Downsampled waveform envelope |
| `POST` | `/api/jobs` | Re-run analysis for an existing audio record |
| `GET` | `/api/jobs/{id}` | Job status and progress |
| `GET` | `/api/jobs/{id}/result` | Complete structured report |
| `GET` | `/api/jobs/{id}/stems` | Separated-stem metadata |
| `GET` | `/api/jobs/{id}/stems/{name}` | Download a stem |
| `GET` | `/api/history` | Paginated history |
| `GET/DELETE` | `/api/history/{id}` | Report detail or deletion |
| `GET` | `/api/export/{id}.csv` | CSV export |
| `GET` | `/api/export/{id}.json` | JSON export |
| `GET` | `/api/emergency/{id}` | Emergency event |
| `GET` | `/api/emergency/by-job/{id}` | Emergency event for a job |
| `POST` | `/api/emergency/{id}/acknowledge` | Acknowledge an event |
| `POST` | `/api/notifications/{id}/send` | Manual notification dispatch |
| `POST` | `/api/notifications/test` | Test the configured channels |

Interactive API documentation is available at `/docs`.

---

## Risk model

The score is the sum of transparent signal contributions, clamped to 0–100:

- emergency sound labels (weighted by confidence, capped at 45),
- distress language in the transcript (capped at 40),
- acoustic energy/brightness (capped at 15),
- contextual interpretation level (0–22).

Music mitigation subtracts 3 points when other evidence exists, or 10 points when music is the only explanation for high energy. Three or more speakers with distress language adds 3 points. Bands are:

| Score | Severity |
| --- | --- |
| 0–20 | PEACEFUL |
| 21–40 | INFO |
| 41–70 | WARNING |
| 71–100 | CRITICAL |

The report lists every factor, its contribution, the evidence trail, a recommended response, and an explicit statement that the result is decision support rather than a confirmed emergency.

---

## Screenshots and report

The report sources live in `report_src/content`. Captured UI screenshots are in `report_src/images`:

- `screenshot_login.png`
- `screenshot_workspace.png`
- `screenshot_history.png`
- `screenshot_report_overview.png`
- `screenshot_report_transcript.png`
- `screenshot_report_signals.png`
- `screenshot_report_context.png`
- `screenshot_settings.png`
- `screenshot_mobile_workspace.png`

Regenerate them while the backend and seeded demo are running:

```powershell
python scripts/capture_screenshots.py
```

Build the report:

```powershell
python report_src/build_report.py
python report_src/verify_report.py
```

The build writes `AudioMind_Project_Report.docx`, `.pdf`, and `.md` in the project root.

---

## Honest limitations

- The tested environment does not include Whisper, AST, Demucs, librosa, PyTorch, or FFmpeg. The application therefore runs in heuristic mode and labels every fallback in the report.
- The DSP sound-event classifier is an explainable heuristic, not a trained AudioSet model. It can confuse tonal music with alarms and should not be treated as a classifier benchmark.
- Speaker diarisation is MFCC clustering with a silhouette estimate; it is not a neural diarisation system.
- The filter-based stems are useful for inspection but are not comparable to learned source separation.
- The transcript is empty when no ASR engine is installed; no text is fabricated.
- Notification delivery is simulated by default. Live delivery was tested only against an offline SMTP double, not a real provider account.
- The prototype has no institutional deployment, clinical validation, or emergency-service certification.

## Safety notice

AudioMind is a decision-support prototype. It must not be used as the sole basis for emergency action. Always verify the evidence, contact the appropriate configured recipient, and call professional emergency services when a situation is confirmed.
