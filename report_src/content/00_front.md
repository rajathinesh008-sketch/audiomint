# DOCUMENTATION NOTE

This report has been prepared from the AudioMind project documentation and the implementation facts supplied for the project. It describes the system as documented and does not claim measurements, accuracy figures, or experimental results that were not recorded. Where a detail was not available, the report either omits it or states that it is not documented rather than inventing a value.

Personal identifiers such as the author name, institution, department, guide, and registration number were not available in the project workspace. They are therefore intentionally omitted from the title page instead of being fabricated. Screenshot image files were also unavailable; Appendix I provides descriptive screen sections and captions without pretending that images exist. The original source tree was not present in the workspace, so Appendix II presents illustrative implementation patterns that explain the documented interfaces and control flow, and it clearly labels them as illustrative rather than verbatim project code.

These notes are intended to keep the report technically honest and auditable. All statements about the system should be read together with the documented limitations in Chapter 12 and the testing gaps in Chapter 11.

# ABSTRACT

AudioMind is a full-stack, deep-learning-based audio intelligence and emergency detection system. It accepts audio through file upload or microphone recording and processes the recording through a nine-stage artificial intelligence pipeline. The pipeline performs audio preprocessing and acoustic analysis, speech recognition with OpenAI Whisper, MFCC-based speaker analysis, sound event classification with the Audio Spectrogram Transformer, music analysis, audio source separation with Facebook Demucs, contextual understanding with Google Gemini 2.0 Flash, explainable emergency risk assessment, and notification dispatch.

The system is designed to address a practical problem: understanding a complex audio recording usually requires several unrelated tools, and the results must be combined manually. AudioMind integrates these capabilities into one workflow and produces a structured analysis report containing the transcript, speaker segments, detected sound events, music characteristics, acoustic features, separated sources, contextual interpretation, emergency risk score, severity, risk factors, supporting evidence, reasoning, and a recommended response. The emergency assessment combines multiple signals rather than relying on a single classifier, and the risk score is mapped to four severity levels: PEACEFUL (0–20), INFO (21–40), WARNING (41–70), and CRITICAL (71–100).

The application is implemented with React 19 and Vite 8 on the frontend and Python, FastAPI, Uvicorn, Pydantic, and SQLite with aiosqlite on the backend. It includes user registration, login, session management, profile and settings features, analysis history, export, and emergency notifications through SMTP/Gmail email, Twilio SMS, and Twilio voice calls. Notifications can operate in simulation mode, which logs actions without contacting providers, or in live mode when credentials are configured.

The documented test set includes authentication, end-to-end, pipeline integration, and SMTP simulation tests. The documented end-to-end test contains sixteen steps or assertions, and the project documentation states that these assertions pass. SMTP delivery has been verified in simulation mode. The report also records the documented testing gaps, including the absence of dedicated unit tests for every service, incomplete Gemini integration tests, incomplete CSV export tests, incomplete waveform and separated-stem endpoint tests, no frontend component tests, and the fact that the standalone tests do not currently use the pytest framework.

The main contribution of the project is the integration of multiple audio intelligence models into a single explainable safety-oriented workflow. AudioMind is a decision-support and monitoring prototype. It is not a replacement for emergency services, and it has not been clinically validated or certified for emergency response.

**Keywords:** audio intelligence, emergency detection, speech recognition, speaker analysis, sound event classification, source separation, contextual understanding, explainable risk assessment, FastAPI, React.

# TABLE OF CONTENTS

[[TOC]]

[[PAGEBREAK]]

# LIST OF FIGURES

[[LOF]]

[[PAGEBREAK]]

# LIST OF TABLES

[[LOT]]

[[PAGEBREAK]]

# LIST OF ABBREVIATIONS

TABLE_NOCAP: Abbreviations used in this report

| Abbreviation | Expansion |
|---|---|
| AI | Artificial Intelligence |
| API | Application Programming Interface |
| ASR | Automatic Speech Recognition |
| AST | Audio Spectrogram Transformer |
| BPM | Beats Per Minute |
| CSS | Cascading Style Sheets |
| CSV | Comma-Separated Values |
| DB | Database |
| DFD | Data Flow Diagram |
| ER | Entity–Relationship |
| FFmpeg | Fast Forward Moving Picture Experts Group (audio and video toolkit) |
| HPSS | Harmonic–Percussive Source Separation |
| HTTP | Hypertext Transfer Protocol |
| JSON | JavaScript Object Notation |
| LLM | Large Language Model |
| MFCC | Mel-Frequency Cepstral Coefficients |
| OTP | One-Time Password |
| PBKDF2 | Password-Based Key Derivation Function 2 |
| REST | Representational State Transfer |
| SMTP | Simple Mail Transfer Protocol |
| SMS | Short Message Service |
| SQL | Structured Query Language |
| STT | Speech-to-Text |
| UI | User Interface |
| URL | Uniform Resource Locator |
| WAV | Waveform Audio File Format |
