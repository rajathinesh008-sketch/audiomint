# AudioMind Project Report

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

[[PAGEBREAK]]

# CHAPTER 1 – INTRODUCTION

## 1.1 Background

Audio is one of the most information-dense signals available in everyday environments. A single recording can contain spoken language, the identity and turn-taking pattern of several speakers, environmental sounds such as traffic or weather, music, mechanical noise, and the acoustic signature of the room in which the recording was made. Each of these dimensions carries different information about the situation. Speech explains what people are saying, speaker analysis explains who is speaking and when, sound event classification explains what is happening around them, music analysis describes the acoustic and cultural setting, and source separation makes it possible to examine individual components of a mixture.

Traditionally, these dimensions are analysed by separate tools. A transcription service produces text, a speaker diarization tool produces speaker segments, a sound event classifier produces labels, a music information retrieval library produces tempo and key estimates, and a source separation model produces isolated stems. Combining the outputs is usually a manual exercise. The user must open several applications, align timestamps, resolve conflicting labels, and write a summary. This process is slow, difficult to reproduce, and poorly suited to safety monitoring, where the time between an audio event and a response can matter.

Deep learning has changed what is practical. OpenAI Whisper provides robust speech recognition across varied recording conditions. The Audio Spectrogram Transformer (AST) classifies a wide range of sound events using the AudioSet taxonomy. Facebook Demucs separates a mixture into vocals, drums, bass, and other components. Google Gemini 2.0 Flash can interpret combined textual and acoustic evidence and describe the context of a scene. Libraries such as librosa and scikit-learn provide the signal processing and clustering tools needed for acoustic analysis and speaker grouping. These models are mature enough to be composed into a single pipeline, but composing them responsibly requires more than calling them in sequence. The system must handle heterogeneous audio formats, filter unreliable transcripts, estimate an unknown number of speakers, combine evidence from models with different output formats, and present the result in a way that a human can inspect.

AudioMind was developed around this integration problem. It treats audio intelligence and emergency detection as two parts of the same workflow. The system analyses the recording, builds a contextual interpretation, and then produces an explainable emergency risk assessment. The assessment is not a single opaque label. It is a score between 0 and 100, a severity level, a list of risk factors, supporting evidence, reasoning, and a recommended response. When the assessment indicates that attention is required, the system can dispatch notifications through email, SMS, and voice calls. The complete result is stored in history so that it can be reviewed, compared, and exported.

The safety dimension is important, but it must be described carefully. AudioMind is a decision-support and monitoring prototype. It can detect emergency-related sound labels and distress-related language, and it can combine those signals with acoustic energy and contextual interpretation. It does not replace emergency services, it does not guarantee that an emergency will be detected, and it has not been clinically validated or certified for emergency response. Its value lies in bringing multiple signals together, making the reasoning visible, and reducing the manual effort required to understand a recording.

## 1.2 Project Overview

AudioMind is a context-aware audio intelligence and emergency detection system. It is implemented as a full-stack web application. The frontend is built with React 19, Vite 8, lucide-react, and a custom Vanilla CSS design system. The backend is built with Python, FastAPI, Uvicorn, Pydantic, python-dotenv, and SQLite accessed through aiosqlite. The application exposes approximately thirty-one API route handlers and organizes its backend logic into a main application file of approximately 981 lines and approximately ten specialized service modules. The frontend contains approximately twelve React components and a CSS design system of approximately 1,574 lines.

The system accepts audio in two ways. A user can upload an audio file in a supported format, or can record audio directly through the browser microphone. The audio is decoded and normalized before analysis. The decoding path uses a fallback chain of FFmpeg, soundfile, librosa, and pydub so that a file that is not handled by one decoder can still be processed by another. The normalized audio is then passed through the nine-stage pipeline:

1. Preprocessing and acoustic analysis.
2. Whisper speech recognition.
3. MFCC-based speaker diarization.
4. AST sound event classification.
5. Music analysis.
6. Demucs source separation.
7. Gemini contextual understanding.
8. Explainable emergency risk assessment.
9. Notification dispatch.

The pipeline produces a structured analysis report. The report can contain the audio information, transcript, speaker segments, detected sound events, music analysis, acoustic features, separated audio sources, contextual understanding, emergency risk score, emergency severity, risk factors, supporting evidence, reasoning, and recommended response. The report is displayed in the frontend and stored in the database for later review. Users can browse their analysis history and export previous results.

The emergency assessment combines several signals: emergency-related AST labels, distress-related transcript keywords, acoustic energy, the Gemini emergency assessment, and music-related mitigation factors. The combination is designed to be more robust than a single prediction. A loud alarm alone may indicate danger, but a loud alarm in a recording that Gemini identifies as a music performance may be less concerning. A transcript may contain a word such as “help” in a casual context, but the same word combined with a scream, a crash, and a high-energy acoustic profile deserves more attention. The system records the factors and evidence behind the score so that a reviewer can understand why a particular severity was assigned.

Notifications are handled through SMTP/Gmail for email, Twilio for SMS, and Twilio Voice for voice calls. The system distinguishes three emergency categories: Medical, Police, and Fire/Rescue. It supports two notification modes. In simulation mode, the system logs the notification action without sending a real emergency message. In live mode, it can send actual email, SMS, and voice messages when the required credentials and recipient settings are configured. Simulation mode is important because it allows the workflow to be tested without contacting real recipients.

The application also includes registration, login, session management, profile management, password reset, OTP verification, and user settings. Sessions last approximately twenty-four hours. Passwords are hashed with PBKDF2-HMAC-SHA256 using approximately 100,000 iterations. Configuration and API credentials are supplied through environment variables rather than being embedded in the frontend.

FIGURE: 1.1 | images/figure_1_1.png | Overview of AudioMind

Figure 1.1 presents the overall overview of AudioMind, an intelligent audio analysis and emergency detection system designed to analyze and understand complex audio recordings. The system allows users to upload audio files or record audio through a microphone. The recorded or uploaded audio is processed by the system to identify speech, speakers, sound events, music, and different audio sources. The extracted information is combined to understand the overall audio context and identify possible emergency situations.

The upper part of Figure 1.1 shows the input and preparation stages. Audio arrives through file upload or microphone recording, and the preprocessing stage decodes the input using the documented fallback chain, normalizes it to WAV, and extracts acoustic characteristics such as BPM, harmonic ratio, spectral centroid, frequency bands, and energy. These features provide a numerical description of the recording that is used alongside the model outputs.

The central part of the figure shows the nine-stage artificial intelligence pipeline. The stages are numbered to show the order in which they execute. Speech recognition, speaker analysis, sound event classification, music analysis, and source separation run on the prepared audio. Their outputs are then passed to Gemini for contextual understanding. The final two stages convert the combined evidence into an emergency risk assessment and, when required, a notification action.

The lower part of Figure 1.1 shows the report, history, and notification outputs. AudioMind produces a structured analysis report and stores it for later review. Emergency risk assessment results are presented with severity, risk factors, evidence, reasoning, and a recommended response. Notifications can be sent through email, SMS, and voice calls in simulation or live mode. Thus, the overview in Figure 1.1 represents the major components and overall workflow of the AudioMind system.

## 1.3 Motivation

The motivation for AudioMind comes from four observations.

First, audio analysis is fragmented. A user who wants a complete understanding of a recording may need a transcription tool, a speaker diarization tool, a sound event classifier, a music analysis tool, and a source separation tool. Each tool has its own input format, output format, and interface. The user must correlate the results manually, often by reading timestamps and listening to the recording repeatedly. This is inefficient and makes it difficult to produce a consistent report.

Second, the context of an audio recording is greater than the sum of its individual labels. A transcript can say “I can't breathe” in a film, a song, or a genuine emergency. A sound event classifier can detect a scream in a concert recording. A music analyzer can identify a loud performance that raises acoustic energy without indicating danger. A system that examines these signals together, and explains how they interact, can produce a more useful assessment than a system that reports each label independently. AudioMind is motivated by the need to fuse these signals rather than simply concatenate them.

Third, safety monitoring benefits from timely and understandable alerts. In many settings, a person may not be able to listen to every recording in real time. An automated system that highlights possible emergencies, provides evidence, and sends notifications to configured contacts can support a faster review. The emphasis on explainability is deliberate: a risk score without reasons is difficult to trust, and a false alarm without evidence is difficult to investigate. AudioMind therefore records the factors, evidence, reasoning, and recommended response behind each assessment.

Fourth, the underlying models are now accessible enough to be integrated into a single application. Whisper, AST, Demucs, and Gemini can be called from Python services, and libraries such as librosa and scikit-learn provide the supporting signal processing and clustering. The engineering challenge is no longer whether individual models can be run, but how to orchestrate them reliably, handle their failure modes, and present their outputs in a coherent product. AudioMind addresses that engineering challenge.

The project is also motivated by a gap between audio intelligence and safety workflows. Audio intelligence tools are often designed for media analysis, research, or content production. Emergency alerting tools are often designed around sensors, wearables, or manual triggers. AudioMind explores the space between them: a system that understands the content of a recording and can escalate a possible emergency through familiar communication channels. This combination is treated as a prototype and a decision-support tool, not as a certified emergency response system.

## 1.4 Objectives

The objectives of AudioMind are stated below. Each objective is followed by a short explanation of how it is reflected in the system.

1. **Build an end-to-end audio analysis platform using deep learning.** The platform covers the complete path from audio input to report generation, rather than exposing isolated models or scripts.

2. **Implement a multi-stage audio processing pipeline.** The nine stages are orchestrated so that the output of one stage becomes the input or supporting evidence for the next.

3. **Convert speech into text.** OpenAI Whisper, using the `whisper-base` model, produces the transcript. A filtering layer removes common hallucination patterns and repeated meaningless phrases.

4. **Identify different speakers.** MFCC features, agglomerative clustering, and silhouette analysis are used to estimate the number of speakers and to produce speaker segments.

5. **Detect environmental and emergency-related sounds.** The Audio Spectrogram Transformer, fine-tuned on AudioSet, classifies sound events across 527 categories using full-audio and sliding-window analysis.

6. **Analyze music and acoustic characteristics.** Harmonic–percussive source separation, tempo and BPM estimation, chroma analysis, key estimation, and genre heuristics describe the musical content and the acoustic environment.

7. **Separate mixed audio sources.** Facebook Demucs with the HT-Demucs model produces two-stem or four-stem separations, including vocals, drums, bass, and other components.

8. **Understand audio context using Gemini AI.** Google Gemini 2.0 Flash combines the outputs of the earlier stages to describe the scene, interpret the sounds, and contribute an emergency assessment.

9. **Develop an explainable emergency risk assessment.** The system combines emergency-related AST labels, distress-related transcript keywords, acoustic energy, the Gemini assessment, and music-related mitigation factors into a score from 0 to 100 with a severity level, risk factors, evidence, reasoning, and a recommended response.

10. **Provide automated email, SMS, and voice notifications.** SMTP/Gmail, Twilio SMS, and Twilio Voice are used to contact configured recipients. Simulation and live modes allow the workflow to be tested safely.

11. **Develop a user-friendly web interface.** The React frontend supports registration, login, audio upload, microphone recording, analysis progress, waveform display, a multi-track timeline, reports, emergency information, history, export, and settings.

12. **Implement secure authentication and session management.** Passwords are hashed with PBKDF2-HMAC-SHA256, sessions expire after approximately twenty-four hours, and credentials are supplied through environment variables.

13. **Support simulation and live notification modes.** Simulation mode logs notification actions without sending real messages, while live mode can use configured email, SMS, and voice providers.

TABLE: 1.1 | Objectives of AudioMind and the corresponding system capabilities

| Objective | Corresponding capability in AudioMind |
|---|---|
| End-to-end audio analysis | Upload or record audio, run the pipeline, and receive a structured report in one workflow |
| Multi-stage processing | Nine documented stages with explicit inputs, outputs, and hand-offs |
| Speech-to-text | Whisper `whisper-base` transcription with hallucination and repetition filtering |
| Speaker identification | MFCC features, agglomerative clustering, and silhouette analysis |
| Sound event detection | AST classification over 527 AudioSet categories, with full-audio and sliding-window analysis |
| Music and acoustic analysis | HPSS, BPM, chroma, key estimation, genre heuristics, and acoustic descriptors |
| Source separation | HT-Demucs two-stem and four-stem separation |
| Contextual understanding | Gemini 2.0 Flash scene description, sound interpretation, and summary |
| Explainable risk assessment | Multi-signal score from 0 to 100 with severity, factors, evidence, reasoning, and response |
| Notifications | SMTP/Gmail email, Twilio SMS, and Twilio Voice in simulation or live mode |
| User interface | React 19 and Vite 8 application covering the complete analysis workflow |
| Authentication and security | Registration, login, sessions, PBKDF2 hashing, OTP, password reset, and settings |
| Simulation and live modes | Safe logging mode and configured provider mode |

## 1.5 Scope

The scope of AudioMind is defined by the capabilities that are implemented and documented, and by the boundaries that are deliberately excluded. The system covers audio input through file upload and microphone recording, the nine-stage analysis pipeline, contextual understanding, emergency risk assessment, notification dispatch, authentication and session management, analysis history, export, and user settings. It includes a React frontend, a FastAPI backend, a SQLite database, and a deployment on Render.com for the backend API.

The system is intended for recorded or uploaded audio. It is not a continuous real-time streaming monitor. A user starts an analysis job for a specific recording, and the backend processes that recording. The frontend displays progress while the job is running. This job-based design is appropriate for the documented implementation, but it means that the system does not listen continuously to a microphone feed or process an unbounded stream.

The emergency assessment is a decision-support feature. It produces a risk score, severity, factors, evidence, reasoning, and a recommended response. It does not automatically contact emergency services, and it does not guarantee that a real emergency will be detected. Notifications are sent to configured recipients through email, SMS, and voice providers. The system supports a simulation mode so that the workflow can be exercised without sending real messages. Live mode requires the operator to configure the relevant credentials and recipient details.

The project does not include a mobile application, a multi-language interface, a distributed task queue, or a formal clinical validation. These are documented as future enhancements or as limitations, not as current features. The system also does not claim accuracy, precision, recall, F1-score, latency, or throughput figures, because such measurements were not recorded in the project documentation. The evaluation in Chapter 12 is therefore qualitative and evidence-based.

TABLE: 1.2 | Scope boundaries of the AudioMind project

| Area | In scope | Out of scope or not documented |
|---|---|---|
| Audio input | File upload and browser microphone recording | Continuous real-time streaming |
| Analysis | Nine-stage pipeline, contextual understanding, risk assessment | Certified emergency detection or clinical diagnosis |
| Languages | Speech recognition through Whisper, with the documented model configuration | A fully localized multi-language user interface |
| Notifications | Email, SMS, and voice calls in simulation or live mode | Automatic dispatch to public emergency services |
| Storage | SQLite history for users, audio records, jobs, results, events, and settings | Distributed or horizontally scaled database architecture |
| Interface | React web application | Native mobile application |
| Deployment | Render.com backend and Vite-built static frontend | A documented public frontend URL or repository URL |
| Evaluation | Documented functional tests and qualitative review | Benchmark accuracy, latency, or load-test results |

The scope is also shaped by responsible use. AudioMind processes potentially sensitive recordings, including speech and emergency-related content. The system stores transcripts and analysis results, so access control, credential protection, and data retention practices matter. The project uses session-based authentication and environment variables for secrets, but it does not document a complete retention or deletion policy. This limitation is discussed in Chapters 8 and 12.

In summary, AudioMind is a complete prototype of an integrated audio intelligence and safety workflow. It demonstrates how several deep learning models can be orchestrated behind a single application, how their outputs can be fused into an explainable assessment, and how the result can be delivered to users through reports, history, and notifications. Its boundaries are equally important: it is a monitored, job-based, decision-support system rather than a certified emergency service.

[[PAGEBREAK]]

# CHAPTER 2 – PROBLEM IDENTIFICATION

## 2.1 Existing Scenario

In the existing scenario, a person who needs to understand a complex audio recording usually works with several independent tools. A transcription service converts speech into text. A separate speaker diarization tool labels who spoke when. A sound event classifier or a general audio tagging service identifies environmental sounds. A music information retrieval tool estimates tempo, key, and genre. A source separation tool isolates vocals or instruments. A general-purpose language model may then be asked to summarize the combined text.

This workflow is common in media analysis, research, customer support review, and security review. It is also common in informal safety monitoring, where a person listens to a recording and tries to decide whether a sound or phrase indicates danger. The tools are often capable individually. The difficulty lies in the spaces between them.

The first problem is format and interface fragmentation. Each tool may accept a different audio format, impose a different file size limit, and return a different output schema. A recording that works in one tool may fail in another. The user must convert files, re-upload them, and reconcile timestamps. AudioMind addresses this by accepting multiple formats and using a decoding fallback chain of FFmpeg, soundfile, librosa, and pydub before normalizing the audio to WAV.

The second problem is temporal alignment. A transcript has sentence-level timestamps, speaker diarization has speaker-turn boundaries, sound event classification has window-level labels, and music analysis has frame-level features. Combining these outputs requires a common timeline. Without one, the user cannot easily answer questions such as “what was happening when the speaker raised their voice?” or “did the alarm overlap with the shout?” AudioMind runs its analyses on the same prepared audio and assembles the results into a single report with a shared temporal context.

The third problem is interpretation. A list of labels is not an explanation. A transcript that contains the word “help” is not necessarily an emergency. A sound event labelled “scream” may come from a film, a song, or a crowd. A high-energy acoustic profile may come from a concert. The user must interpret the combination. AudioMind introduces a contextual stage using Gemini 2.0 Flash and an explainable risk assessment that records the factors and evidence behind the severity.

The fourth problem is response. Even when a possible emergency is identified, the user must decide whom to contact and through which channel. In a manual workflow, this decision is made outside the analysis tool. AudioMind integrates notification dispatch through email, SMS, and voice calls, with simulation and live modes, so that the analysis and the response can be connected.

## 2.2 Existing System

The existing system can be described as a collection of task-specific components with manual orchestration. It is not a single product in most settings. The components typically include the following.

**Speech recognition tools.** Cloud transcription services and open-source models such as Whisper convert speech into text. They are effective for clear speech, but they can produce hallucinations in silence, music, or noisy segments. They also vary in their handling of overlapping speakers and accented speech. AudioMind uses Whisper `whisper-base` and adds a filtering layer for common hallucination patterns and repeated meaningless phrases.

**Speaker diarization tools.** Speaker diarization identifies speaker turns. Some tools require the number of speakers to be specified in advance. Others estimate the number automatically. The accuracy depends on recording quality, overlap, and the length of the segments. AudioMind uses MFCC features, agglomerative clustering, and silhouette analysis to estimate the number of speakers and to produce segments without requiring the user to provide a speaker count.

**Sound event classifiers.** General audio tagging models classify short windows of audio into a taxonomy of sound events. AudioSet provides a large taxonomy of 527 categories. A classifier may detect an alarm, a scream, glass breaking, a vehicle, music, or nature sounds. The output is a set of labels with confidence values. AudioMind uses the Audio Spectrogram Transformer fine-tuned on AudioSet, with full-audio analysis and a sliding window of approximately two seconds and a hop of approximately one second.

**Music analysis tools.** Music information retrieval libraries estimate tempo, beat positions, chroma, key, and other features. They are useful for describing a recording and for distinguishing music from other sound sources. AudioMind uses harmonic–percussive source separation, tempo and BPM estimation, chroma analysis, key estimation, and genre heuristics. Music analysis also acts as a mitigating factor in the emergency assessment, because a recording that is clearly a musical performance may explain high energy or sustained harmonic content.

**Source separation tools.** Source separation models isolate components of a mixture. Facebook Demucs with the HT-Demucs model can produce two-stem or four-stem outputs, including vocals, drums, bass, and other. This is useful for listening to a specific component, for improving transcription in some cases, and for understanding the structure of a mixed recording. AudioMind stores the separated stems as static resources under `/separated`.

**Contextual interpretation tools.** A general-purpose language model can summarize a transcript or interpret a set of labels. However, the quality depends on the prompt and on the information supplied. If the model receives only a transcript, it cannot know that an alarm was sounding. If it receives only labels, it cannot know what was said. AudioMind supplies the combined outputs of the earlier stages to Gemini 2.0 Flash and asks for a scene description, sound interpretation, contextual understanding, emergency assessment, and summary.

**Alerting tools.** Email, SMS, and voice notification services can deliver messages to configured recipients. They are usually configured separately from the analysis tools. The user must decide when to send an alert and what to include. AudioMind connects the risk assessment to a notification service with three categories (Medical, Police, and Fire/Rescue) and two modes (simulation and live).

The existing system is therefore capable but fragmented. Each component solves a narrow problem well, but the integration is left to the user. The integration is where context is lost, delays are introduced, and errors are difficult to trace.

## 2.3 Drawbacks

The drawbacks of the existing scenario can be grouped into technical, interpretive, operational, and safety-related categories.

**Technical drawbacks.** Separate tools often require different audio formats and preprocessing steps. A user may need to convert a file several times. The tools may produce outputs in incompatible schemas, with different timestamp conventions and different confidence scales. Combining them requires custom scripts or manual work. If one tool fails, the user may not notice that the final report is incomplete. AudioMind addresses this with a shared preprocessing stage, a structured report schema, and a job-based pipeline that records progress and errors.

**Interpretive drawbacks.** A list of labels is not an explanation. A transcript may contain a distress keyword in a harmless context, and a sound event may be misclassified. A system that reports only a binary “emergency” or “no emergency” gives the user little basis for trust or review. AudioMind addresses this by combining multiple signals and by recording risk factors, supporting evidence, reasoning, and a recommended response. The assessment is still a decision-support output, not a guarantee.

**Operational drawbacks.** Manual orchestration is slow. The user must move between tools, wait for each result, and assemble a report. The process is difficult to repeat consistently, and it is difficult to audit later. AudioMind uses an asynchronous job model: the frontend creates an analysis job, the backend runs the pipeline, progress is displayed, and the results are stored in history. This makes the workflow repeatable and reviewable.

**Safety-related drawbacks.** A delay between an audio event and a response can matter in an emergency. A manual workflow may not provide timely alerts, especially outside working hours. A simple threshold-based alert may produce false positives that erode trust, or false negatives that miss a real event. AudioMind uses a multi-signal score and a severity scale, and it supports simulation mode so that the alerting workflow can be tested without contacting real recipients. It does not claim to eliminate false positives or false negatives.

**Security and privacy drawbacks.** Audio recordings and transcripts can contain sensitive personal information. Separate tools may store copies of the audio in multiple locations, increasing the exposure surface. AudioMind centralizes storage in a SQLite database and server-side file directories, and it uses session-based authentication. However, the project does not document a complete retention or deletion policy, and this remains a limitation.

TABLE: 2.1 | Drawbacks of the conventional workflow and the corresponding design response in AudioMind

| Drawback | Consequence in a conventional workflow | AudioMind design response |
|---|---|---|
| Format incompatibility | Files must be converted or re-uploaded for different tools | Decoding fallback chain and normalization to WAV |
| Incompatible output schemas | Results must be manually aligned and reformatted | Structured report assembled by the backend |
| No shared timeline | Difficult to correlate speech, events, and music | Analyses run on the same prepared audio and are combined in one report |
| Transcript hallucinations | Meaningless or repeated text can mislead the user | Whisper transcript filtering and repetition detection |
| Unknown speaker count | Diarization may require a manual speaker count | MFCC clustering with silhouette analysis |
| Single-signal emergency detection | High false-positive or false-negative risk | Multi-signal risk score with evidence and reasoning |
| Opaque alerts | User cannot see why an alert was raised | Risk factors, supporting evidence, and recommended response |
| Manual notification | Delay between detection and response | Integrated email, SMS, and voice dispatch |
| Untestable live alerts | Testing can contact real recipients | Simulation mode that logs actions without sending |
| Fragmented history | Results are scattered across tools | SQLite history with review and export |

## 2.4 Problem Statement

The problem addressed by AudioMind can be stated as follows.

> There is a need for an integrated, explainable, and secure audio intelligence system that can accept heterogeneous audio recordings, analyse speech, speakers, environmental sounds, music, acoustic characteristics, and mixed sources in a single workflow, combine the results into a contextual understanding, assess emergency risk using multiple signals rather than a single prediction, present the assessment with supporting evidence and reasoning, deliver notifications through configurable channels, and retain the results for review and export.

The statement has several implications. The system must be more than a collection of models; it must orchestrate them and manage the hand-offs between stages. It must be more than a classifier; it must explain its assessment. It must be more than an alerting tool; it must connect the alert to the analysis that produced it. It must be more than a demonstration; it must include authentication, history, export, and configuration so that it can be used as an application.

The problem also has a boundary. AudioMind is not intended to replace emergency services or to provide a certified medical or security decision. It is intended to support a human reviewer by organizing evidence, highlighting possible risk, and reducing the time required to understand a recording. The problem statement therefore emphasizes decision support and explainability rather than autonomous emergency response.

## 2.5 Proposed Solution

AudioMind proposes a single web application that combines audio intelligence and emergency detection. The solution has six parts.

**1. A unified input and preprocessing layer.** The user uploads a file or records audio through the browser. The backend decodes the audio using FFmpeg, soundfile, librosa, or pydub, normalizes it to WAV, and extracts acoustic features. This layer hides the variability of audio formats from the rest of the pipeline.

**2. A nine-stage analysis pipeline.** The pipeline runs preprocessing, Whisper speech recognition, MFCC-based speaker analysis, AST sound event classification, music analysis, Demucs source separation, Gemini contextual understanding, emergency risk assessment, and notification dispatch. Each stage has a defined input and output. The outputs are stored in a structured result so that the report can present them together.

**3. A contextual understanding layer.** Gemini 2.0 Flash receives the transcript, speaker information, sound events, music analysis, acoustic features, and source separation information. It produces a scene description, an interpretation of the sounds, an emergency assessment, and a summary. This layer converts a collection of labels into a narrative that a human can review.

**4. An explainable risk assessment layer.** The risk assessment combines emergency-related AST labels, distress-related transcript keywords, acoustic energy, the Gemini assessment, and music-related mitigation factors. It produces a score from 0 to 100, a severity level, risk factors, supporting evidence, reasoning, and a recommended response. The exact weights and thresholds used inside the implementation are not specified in the project documentation, so this report describes the signals and the output structure rather than asserting numerical weights.

**5. A notification layer.** The system maps the assessment to an emergency category (Medical, Police, or Fire/Rescue) and dispatches notifications through email, SMS, and voice calls. Simulation mode logs the action without contacting providers. Live mode uses configured SMTP/Gmail and Twilio credentials. The notification result is recorded with the emergency event.

**6. A product layer.** The React frontend provides registration, login, upload, recording, progress, waveform display, a multi-track timeline, reports, emergency information, history, export, and settings. The backend provides approximately thirty-one route handlers, session management, job tracking, and SQLite persistence. The result is a complete application rather than a set of scripts.

FIGURE: 2.1 | images/figure_2_1.png | Conventional fragmented workflow compared with the integrated AudioMind workflow

Figure 2.1 compares the conventional fragmented workflow with the integrated AudioMind workflow. The left side shows five separate tools for speech-to-text, speaker analysis, sound events, music, and source separation. Their outputs are combined manually by the user, which produces fragmented outputs, limited context, opaque or rule-based alerts, and a delayed response without a unified audit trail.

The right side shows the AudioMind workflow. Audio is uploaded or recorded and passed through the nine-stage pipeline. Gemini provides contextual understanding, and the emergency risk assessment combines multiple signals. The result is a unified report with evidence, followed by email, SMS, or voice notification when required. The report and history are stored for later review and export.

The comparison highlights the central design idea: integration is not simply running several models in one application. It is the deliberate alignment of inputs, outputs, context, and response. AudioMind connects the analysis to the assessment and the assessment to the notification, while preserving the evidence that supports the decision.

## 2.6 Comparison Table

Table 2.2 compares conventional separate audio analysis tools with the integrated AudioMind platform across the dimensions that matter for the project. The comparison is qualitative. It describes capabilities and design differences, not measured performance.

TABLE: 2.2 | Comparison of conventional separate audio analysis tools and the integrated AudioMind platform

| Dimension | Conventional separate tools | AudioMind integrated platform |
|---|---|---|
| Input handling | Each tool may require a different format or preprocessing step | Shared upload or recording, decoding fallback chain, and WAV normalization |
| Speech recognition | Standalone transcription service or model | Whisper `whisper-base` with hallucination and repetition filtering, plus an AssemblyAI fallback in the implementation |
| Speaker analysis | Separate diarization tool, sometimes requiring a known speaker count | MFCC features, agglomerative clustering, and silhouette analysis |
| Sound events | Standalone audio tagging model | AST over 527 AudioSet categories, with full-audio and sliding-window analysis |
| Music analysis | Separate music information retrieval tool | HPSS, BPM, chroma, key estimation, and genre heuristics integrated into the report |
| Source separation | Separate separation model and file management | HT-Demucs two-stem and four-stem separation stored as server resources |
| Contextual understanding | Manual reading and summarization | Gemini 2.0 Flash combines the stage outputs into a scene description and summary |
| Emergency assessment | Binary rule or single classifier, often opaque | Multi-signal score from 0 to 100 with severity, factors, evidence, reasoning, and response |
| Notifications | Separate email, SMS, or voice tool | Integrated SMTP/Gmail, Twilio SMS, and Twilio Voice with simulation and live modes |
| History | Results scattered across tools | SQLite history with analysis reports and emergency events |
| Export | Manual copying or separate reporting | Export from the application |
| Security | Depends on each tool | Registration, login, sessions, PBKDF2 password hashing, and environment-based secrets |
| Auditability | Difficult to reconstruct the workflow | Job records, stored results, and recorded emergency events |
| User experience | Multiple interfaces and manual correlation | One React application covering the complete workflow |

The comparison shows that AudioMind's advantage is not a single model that outperforms every alternative. It is the integration of complementary models into a workflow that preserves context and evidence. A conventional workflow can produce a better transcript or a more detailed music analysis if the user selects specialized tools. AudioMind's contribution is to make the combined analysis accessible, repeatable, and explainable within one application.

The comparison also shows the limits of the project. AudioMind does not claim to be more accurate than specialized tools, and it does not claim to detect every emergency. Its risk assessment is a decision-support output that depends on the quality of the audio, the models, and the configuration. The value of the platform is the organization of evidence and the connection between analysis and response, not a guarantee of correctness.

[[PAGEBREAK]]

# CHAPTER 3 – EMPATHIZE AND DEFINE

## 3.1 Empathy Study

The empathize and define stage is intended to understand the people who would use a system before deciding what the system should do. In a full design project, this stage often involves interviews, observations, surveys, or contextual inquiry. Those activities were not documented for AudioMind. This chapter is therefore a structured empathy exercise based on the intended applications and the documented capabilities of the system. It does not claim that real users were interviewed, that a survey was conducted, or that the needs described here were statistically validated.

The exercise considers a person who has to make sense of an audio recording under time pressure. The person may be a security operator reviewing an incident, a caregiver checking on a family member, a researcher analysing a conversation, or a member of the public who recorded something concerning. These users have different goals, but they share a common problem: the information they need is distributed across speech, sound events, music, and acoustic characteristics, and they must combine it manually.

An empathy map is used to organize the exercise. The map considers what the user might say, think, do, and feel in the context of audio analysis and safety monitoring. The statements in the map are representative expectations, not quotations from real interviews.

TABLE: 3.1 | Empathy map for a representative AudioMind user

| Perspective | Representative observations |
|---|---|
| Says | “I need to know what happened in this recording.” “I do not have time to listen to the whole file several times.” “I need to know whether this is serious.” |
| Thinks | “The transcript alone does not tell me whether someone was in danger.” “I am not sure which tool to trust.” “If the system raises an alert, I need to know why.” |
| Does | Uploads or records audio, reads the transcript, checks the timeline, compares sound events with what was said, and decides whether to escalate. |
| Feels | Concerned about missing a real emergency, frustrated by fragmented tools, cautious about false alarms, and responsible for the outcome. |
| Sees | Multiple tools with different outputs, long recordings, noisy audio, and incomplete context. |
| Hears | Colleagues asking for a quick summary, alerts from other systems, and the pressure to respond quickly. |

The empathy map suggests that the user's central need is not simply transcription or classification. It is a coherent account of the recording that supports a decision. The user needs to know what was said, who said it, what else was happening, whether the combination suggests danger, and what to do next. The system should reduce the effort of assembling that account without hiding the uncertainty.

## 3.2 User Identification

AudioMind has several potential user groups. They are identified here by the role they would play in relation to the system, not by a verified organizational chart. The list is intended to guide requirements and interface design.

**End users** are the people who upload or record audio and read the analysis report. They may be reviewing a personal recording, a meeting, an interview, or an incident. They need a clear report and an understandable risk assessment.

**Safety and security operators** monitor audio or review incidents in an organization. They need fast triage, evidence, and a reliable history. They are likely to care about false alarms, auditability, and the ability to escalate through defined channels.

**Healthcare and caregivers** may use audio monitoring to support a person who needs assistance. This is a potential application, not a clinically validated use. They need privacy, clear language, and a conservative approach to alerts.

**Researchers and developers** may use the platform to analyse audio datasets, compare model outputs, or extend the pipeline. They need access to structured results, separated sources, and export.

**Incident reviewers** examine past events after the fact. They need history, evidence, timestamps, and the reasoning behind an assessment. They may not need real-time alerts, but they need a reliable record.

**Emergency contacts** receive notifications. They may not use the application directly. They need concise, actionable messages that identify the source, the category, and the recommended response.

**Administrators and maintainers** configure credentials, monitor the system, and manage users. They need secure configuration, error visibility, and a clear separation between simulation and live modes.

TABLE: 3.2 | Potential user groups and their relationship to AudioMind

| User group | Primary goal | Interaction with the system |
|---|---|---|
| End users | Understand a recording | Upload or record, read the report, review the risk assessment |
| Safety and security operators | Triage incidents and escalate | Monitor reports, inspect evidence, dispatch notifications |
| Healthcare and caregivers | Support audio monitoring | Review alerts and reports in a privacy-sensitive context |
| Researchers and developers | Analyse audio and extend the pipeline | Use structured outputs, separated stems, and export |
| Incident reviewers | Audit past events | Search history, inspect evidence, compare assessments |
| Emergency contacts | Receive actionable alerts | Receive email, SMS, or voice messages |
| Administrators | Operate the system securely | Configure credentials, manage users, monitor jobs |

## 3.3 User Needs

The needs below are derived from the intended workflow and the documented capabilities. They are expressed as user needs rather than system features so that the design can be evaluated from the user's perspective.

**A unified view of the recording.** The user needs one place where the transcript, speakers, sound events, music, acoustic features, separated sources, context, and risk assessment are presented together. Switching between tools breaks concentration and makes it easy to miss a relationship.

**A reliable transcript.** The user needs a transcript that is readable and trustworthy. Silence, music, and noise can cause speech recognition models to produce repeated or meaningless text. The transcript should be filtered and presented with timestamps so that the user can check it against the audio.

**Speaker awareness.** The user needs to know who is speaking and when. In a multi-speaker recording, the meaning of a phrase can depend on the speaker. Speaker segments help the user follow the conversation and interpret changes in tone or content.

**Sound event context.** The user needs to know what else is happening in the recording. An alarm, a crash, a scream, a vehicle, or music can change the interpretation of the speech. The sound events should be presented with labels and time ranges rather than as a single list.

**Music and acoustic context.** The user needs to distinguish a musical performance from an emergency. Music analysis and acoustic features help explain high energy, sustained harmonic content, and rhythmic patterns. They also support the mitigation logic in the risk assessment.

**Source separation.** The user may need to listen to a specific component, such as the vocals or the background. Separated stems make it easier to examine a dense mixture.

**Contextual understanding.** The user needs a plain-language explanation of the scene. A narrative summary helps a non-specialist understand the combination of signals and reduces the cognitive load of reading raw model outputs.

**An explainable risk assessment.** The user needs more than a label. The system should show the risk score, severity, factors, evidence, reasoning, and recommended response. This helps the user decide whether to trust the assessment and what to do next.

**Timely notification.** When the assessment indicates risk, the user or a configured contact needs to be notified through a channel that is likely to be seen. Email, SMS, and voice calls serve different situations.

**History and export.** The user needs to review past analyses, compare assessments, and export results for a report or an investigation.

**Security and privacy.** The user needs assurance that recordings, transcripts, and personal information are protected. Authentication, session management, and environment-based secrets are minimum requirements.

**Usability.** The user needs a clear interface that shows progress, handles errors, and presents complex results without overwhelming the user.

TABLE: 3.3 | User needs and their importance in the AudioMind workflow

| User need | Why it matters | Related system capability |
|---|---|---|
| Unified view | Reduces tool switching and manual correlation | Structured analysis report |
| Reliable transcript | Supports understanding and search | Whisper with filtering |
| Speaker awareness | Clarifies who said what | MFCC-based speaker analysis |
| Sound event context | Explains the environment | AST classification |
| Music and acoustic context | Distinguishes performance from emergency | Music analysis and acoustic features |
| Source separation | Allows focused listening | HT-Demucs stems |
| Contextual understanding | Converts labels into a narrative | Gemini 2.0 Flash |
| Explainable risk | Supports trust and review | Multi-signal assessment with evidence |
| Timely notification | Connects analysis to response | Email, SMS, and voice dispatch |
| History and export | Supports audit and reporting | SQLite history and export |
| Security and privacy | Protects sensitive audio | Authentication, sessions, environment secrets |
| Usability | Makes complex analysis accessible | React interface and progress display |

## 3.4 Pain Points

The pain points describe what makes the current situation difficult. They are organized around the user's tasks rather than around the system's modules.

**Tool fragmentation.** The user must remember which tool does what, convert files, and move results between applications. Each switch creates an opportunity for error.

**Manual correlation.** The user must align timestamps and decide which outputs are relevant. This is cognitively demanding, especially for long recordings.

**Opaque model outputs.** A label or a confidence value does not explain why the model reached its conclusion. The user may not know whether to trust a detection.

**False alarms.** A system that raises too many alerts becomes noise. A system that raises too few alerts may miss a real event. The user needs a way to inspect the evidence and adjust the response.

**Transcript noise.** Speech recognition models can produce repeated phrases, invented text in silence, or incorrect words in noisy segments. The user must spend time correcting or ignoring these artifacts.

**Unknown speaker count.** Many diarization tools require the user to specify the number of speakers. In real recordings, the number may be unknown or may change.

**Long processing times.** Deep learning models can take time to run. Without progress feedback, the user may assume that the system has failed.

**Unclear escalation.** Even when a risk is identified, the user may not know whom to contact or what to say. A notification workflow that is separate from the analysis adds friction.

**Privacy concerns.** Audio recordings can contain sensitive conversations. The user needs to know where the data is stored and who can access it.

**Inconsistent history.** Results from different tools may be stored in different places, making it difficult to review an incident later.

TABLE: 3.4 | User pain points and their design implications

| Pain point | User impact | Design implication |
|---|---|---|
| Tool fragmentation | Wasted time and lost context | One application for the complete workflow |
| Manual correlation | Cognitive load and errors | Shared timeline and structured report |
| Opaque outputs | Low trust and uncertain decisions | Evidence, reasoning, and risk factors |
| False alarms | Alert fatigue | Multi-signal assessment and severity levels |
| Transcript noise | Reading and correction effort | Hallucination and repetition filtering |
| Unknown speaker count | Manual trial and error | Automatic speaker estimation with silhouette analysis |
| Long processing | Uncertainty and repeated refreshes | Job tracking and progress display |
| Unclear escalation | Delay and inconsistency | Integrated notification categories and channels |
| Privacy concerns | Reluctance to use the system | Authentication, sessions, and protected configuration |
| Inconsistent history | Difficult audit and review | Centralized SQLite history and export |

## 3.5 User Persona

The persona below is a composite. It is not a real person, and it is not based on an interview. It is a design tool that represents a plausible user whose needs are consistent with the intended applications. The persona is deliberately detailed so that the requirements can be evaluated against a concrete scenario.

TABLE: 3.5 | Composite user persona for AudioMind

| Attribute | Description |
|---|---|
| Name | Alex (composite persona) |
| Role | Safety operations analyst in a mid-sized organization |
| Environment | Desktop browser, shared office, occasional remote work |
| Technical comfort | Comfortable with web applications; not a machine learning specialist |
| Main task | Review audio recordings flagged by staff or sensors and decide whether to escalate |
| Frequency | Several recordings per day, with peaks during incidents |
| Goals | Understand what happened quickly, identify possible emergencies, document evidence, and notify the right contact |
| Frustrations | Switching between tools, unclear model outputs, repeated transcript errors, and alerts without explanations |
| Information needs | Transcript, speaker turns, sound events, music context, risk score, evidence, and recommended response |
| Constraints | Time pressure, privacy obligations, and a need to avoid false alarms |
| Success criterion | A clear report that supports a defensible decision and can be shared with a reviewer |

Alex's workflow begins when a recording is flagged. Alex uploads the file, waits for the analysis, and reads the report. The first question is usually “what is this recording?” The transcript and the contextual summary answer that question. The second question is “who is speaking, and what else is happening?” The speaker segments and sound events answer that question. The third question is “is this serious?” The risk score, severity, factors, and evidence answer that question. The fourth question is “what should I do?” The recommended response and the notification options answer that question.

If the report is unclear, Alex may listen to the separated stems or replay a segment. If the risk is high, Alex may send a notification to a configured contact. If the risk is low, Alex may close the report and move on. In both cases, Alex expects the result to be stored in history so that the decision can be reviewed later.

## 3.6 User Expectations

The expectations below describe what a user would reasonably expect from an integrated audio intelligence and emergency detection system. They are not claims that every expectation is fully satisfied by the current implementation. Chapter 12 evaluates the implementation against these expectations.

**Clarity.** The interface should explain what the system is doing and what each result means. Technical labels should be accompanied by plain-language descriptions.

**Speed.** The system should show progress and avoid leaving the user without feedback. The documented implementation uses job tracking and progress polling.

**Accuracy.** The system should produce a useful transcript and reliable sound event labels. The project documentation does not provide accuracy metrics, so the report does not claim a specific level of accuracy.

**Transparency.** The risk assessment should show its factors and evidence. The user should be able to see why a severity was assigned.

**Control.** The user should be able to choose simulation or live mode, configure notification channels, and decide whether to escalate.

**Privacy.** The system should protect audio, transcripts, and personal information. Access should require authentication, and credentials should not be exposed in the frontend.

**Consistency.** The same recording should produce a structured report that can be compared with other reports. History should preserve the result.

**Recoverability.** If a stage fails, the system should report the failure clearly and allow the user to retry or investigate. The documented implementation includes fallback decoding and an AssemblyAI fallback for speech recognition, but it does not document a complete retry policy for every stage.

**Accessibility.** The interface should be usable on a standard desktop browser and should present information in a readable layout. The project uses a custom CSS design system and lucide-react icons.

TABLE: 3.6 | User expectations and evaluation questions

| Expectation | Evaluation question |
|---|---|
| Clarity | Can a non-specialist understand the report and the risk assessment? |
| Speed | Does the interface show progress and avoid unnecessary waiting? |
| Accuracy | Are the transcript and sound events plausible for the test audio? |
| Transparency | Are the risk factors and evidence visible? |
| Control | Can the user choose simulation or live mode and configure notifications? |
| Privacy | Are recordings and credentials protected? |
| Consistency | Is the report structure stable across analyses? |
| Recoverability | Are failures explained, and can the user recover? |
| Accessibility | Is the interface readable and navigable on a standard browser? |

## 3.7 Refined Problem Definition

The empathy and define stage refines the problem statement from Chapter 2. The refined definition is:

> A user who needs to understand an audio recording, and who may need to act on a possible emergency, requires a single workflow that presents speech, speakers, sound events, music, acoustic characteristics, and separated sources in a coherent report; explains the context in plain language; assesses risk using multiple signals; shows the evidence and reasoning behind the assessment; supports a controlled notification response; and preserves the result for review. The workflow must be usable under time pressure, must protect sensitive audio, and must be honest about uncertainty.

This definition has three consequences for the design.

First, the report is the primary product. The models are means to an end. The interface must organize their outputs around the user's questions, not around the internal pipeline.

Second, explainability is not an optional feature. The risk assessment must show its factors and evidence so that the user can decide whether to trust it. A score without reasons would not satisfy the refined problem definition.

Third, the notification workflow must be controlled. The user must be able to test the workflow in simulation mode before enabling live messages. The system must distinguish between a decision-support assessment and a real emergency response.

FIGURE: 3.1 | images/figure_3_1.png | Stakeholder view of the AudioMind ecosystem

Figure 3.1 presents a stakeholder view of the AudioMind ecosystem. The system is at the centre, surrounded by the groups that may interact with it: end users, safety and security operators, healthcare and caregivers, researchers and developers, incident reviewers, and emergency contacts.

The figure is a composite view based on the intended applications of the system. It is not derived from primary interviews, and it does not represent a verified organizational structure. Its purpose is to show that AudioMind serves different roles. End users need understanding, operators need triage and escalation, caregivers need privacy-sensitive monitoring, researchers need structured outputs, reviewers need history and evidence, and emergency contacts need actionable notifications.

The stakeholder view reinforces the refined problem definition. A single interface cannot optimize for every group in the same way, but it can provide a shared report, a shared evidence trail, and a controlled notification workflow. The design of the interface and the requirements in Chapter 5 follow from this view.

[[PAGEBREAK]]

# CHAPTER 4 – IDEATION

## 4.1 Idea Generation

The ideation stage explores possible directions before selecting the final concept. The ideas below were generated by considering the user needs from Chapter 3, the technical capabilities available to the project, and the boundary between audio intelligence and safety monitoring. The list is not a chronological record of a workshop. It is a structured summary of the concept space that the project could occupy.

**Idea 1: A standalone transcription application.** The simplest concept is a web application that accepts audio and returns a transcript. It would use Whisper and provide a clean reading interface. The concept is technically feasible and useful, but it does not address speaker analysis, sound events, music, context, or emergency detection. It would compete with many existing transcription services.

**Idea 2: A sound event detector.** A second concept focuses on environmental sound classification. It would use AST to detect alarms, screams, vehicles, music, and other events. It could support security monitoring, but it would not explain speech or context. A sound event label alone is often ambiguous.

**Idea 3: A speaker analytics tool.** A third concept focuses on diarization and speaker statistics. It would identify speakers, measure talking time, and visualize turn-taking. It would be useful for meetings and interviews, but it would not address environmental sounds or emergencies.

**Idea 4: A music analysis tool.** A fourth concept focuses on tempo, key, genre, and source separation. It would serve musicians and producers, but it would not address speech or safety.

**Idea 5: An emergency sound alert device.** A fifth concept focuses on a dedicated hardware or software monitor that listens for emergency sounds and sends alerts. It would be narrow and could be effective for specific sounds, but it would lack the contextual understanding needed to distinguish a real emergency from a film, a song, or a noisy environment.

**Idea 6: A general audio chatbot.** A sixth concept allows the user to ask questions about a recording in natural language. It would use a language model and a transcript. It could be engaging, but it would not necessarily analyse sound events, music, or sources, and it would not provide a structured risk assessment.

**Idea 7: An integrated audio intelligence and emergency detection platform.** The seventh concept combines the previous capabilities into one workflow. It accepts audio, runs a multi-stage pipeline, produces a structured report, assesses emergency risk using multiple signals, and supports notifications. It is broader and more complex than the other ideas, but it directly addresses the refined problem definition.

**Idea 8: An API-only audio analysis service.** An eighth concept provides the pipeline as an API without a full user interface. It would be useful for developers, but it would not demonstrate the user-facing workflow, history, or notification configuration. It could be a future extension of the platform.

**Idea 9: A mobile emergency monitoring application.** A ninth concept focuses on a mobile app that records audio and sends alerts. It would be convenient, but it would introduce platform-specific development and would not necessarily provide the depth of analysis available in a desktop web application.

**Idea 10: A research notebook for audio model comparison.** A tenth concept provides an environment for comparing Whisper, AST, Demucs, and other models on a dataset. It would be useful for research, but it would not address the operational needs of a safety reviewer.

## 4.2 Brainstorming

The brainstorming stage groups the ideas into capability clusters and examines how they could be combined.

**Cluster A: Speech understanding.** Transcription, speaker diarization, keyword analysis, and summarization. These capabilities answer the question “what was said, and who said it?”

**Cluster B: Environmental understanding.** Sound event classification, acoustic feature extraction, and music analysis. These capabilities answer the question “what else was happening?”

**Cluster C: Source understanding.** Source separation and stem playback. These capabilities answer the question “what are the components of the mixture?”

**Cluster D: Contextual reasoning.** A language model that combines the outputs of Clusters A, B, and C. This capability answers the question “what does the combination mean?”

**Cluster E: Safety decision support.** A risk assessment that combines emergency-related labels, distress keywords, acoustic energy, contextual reasoning, and music mitigation. This capability answers the question “how serious is this, and why?”

**Cluster F: Response and record.** Notification dispatch, history, export, and user settings. These capabilities answer the question “what should happen next, and how can it be reviewed?”

The clusters suggest that the strongest concept is not a single capability but an integration of complementary capabilities. Speech understanding alone cannot explain an alarm. Environmental understanding alone cannot explain a cry for help. Contextual reasoning alone cannot detect what it has not been given. Safety decision support needs the outputs of the other clusters. Response and record need a stable report structure.

The brainstorming also identifies technical dependencies. The contextual stage depends on the transcript, speaker segments, sound events, music analysis, and acoustic features. The risk assessment depends on the contextual stage and on the emergency-related signals. The notification stage depends on the risk assessment and on user settings. The report depends on all of the stages. These dependencies imply a pipeline architecture with a shared result object.

A second brainstorming theme is the user's tolerance for complexity. A single report with every raw model output would be overwhelming. The interface should present a summary first, then allow the user to inspect details. The report should therefore have a layered structure: an overview, a transcript, a timeline, sound events, music, sources, context, and risk. This layered structure is reflected in the frontend design.

A third theme is safety. The system should not send live messages by default. Simulation mode should be the safe path for testing. Live mode should require explicit configuration. The risk assessment should be presented as decision support, not as a command. These principles influence the notification design and the wording of the interface.

## 4.3 Idea Evaluation

The ideas were evaluated against criteria that reflect both user value and project feasibility. The ratings in Table 4.1 are qualitative design judgements, not measured performance results. They are intended to make the reasoning behind the selected concept explicit.

The criteria are:

- **User value:** how directly the idea addresses the refined problem definition.
- **Technical feasibility:** whether the idea can be implemented with the documented technologies and within the project scope.
- **Integration potential:** whether the idea can combine multiple audio intelligence capabilities.
- **Explainability:** whether the idea can show evidence and reasoning.
- **Safety relevance:** whether the idea supports emergency detection or response.
- **Scope control:** whether the idea can be completed without an unrealistic number of additional features.

TABLE: 4.1 | Qualitative evaluation of the candidate concepts

| Idea | User value | Technical feasibility | Integration potential | Explainability | Safety relevance | Scope control |
|---|---|---|---|---|---|---|
| Standalone transcription | Medium | High | Low | Medium | Low | High |
| Sound event detector | Medium | High | Low | Low | Medium | High |
| Speaker analytics | Medium | High | Low | Medium | Low | High |
| Music analysis | Low to medium | High | Low | Medium | Low | High |
| Emergency sound alert device | High for specific sounds | Medium | Low | Low | High | Medium |
| General audio chatbot | Medium | Medium | Medium | Medium | Low | Medium |
| Integrated audio intelligence and emergency detection | High | Medium | High | High | High | Medium |
| API-only analysis service | Medium | High | High | Medium | Medium | High |
| Mobile emergency monitoring | High | Low to medium | Medium | Medium | High | Low |
| Research model comparison notebook | Low to medium | High | Medium | Medium | Low | Medium |

The integrated platform receives the strongest overall assessment. It has high user value because it addresses the complete problem rather than a single task. It has high integration potential because it combines speech, sound events, music, sources, and context. It has high explainability because the risk assessment can expose factors and evidence. It has high safety relevance because it connects analysis to notification. Its technical feasibility is rated medium rather than high because it requires the coordination of several models, a job system, a database, and a frontend. Its scope control is rated medium because the feature set is broad and must be managed carefully.

The standalone tools receive high feasibility and scope-control ratings, but they do not satisfy the integrated problem definition. The emergency sound alert device has high safety relevance, but it lacks the contextual understanding needed to reduce false alarms. The mobile application has high potential user value, but it would require a separate platform and is better treated as a future enhancement. The API-only service is a plausible future extension, but it would not demonstrate the user-facing workflow that the project aims to deliver.

## 4.4 Selected Idea

The selected idea is the integrated audio intelligence and emergency detection platform. The selection is based on three arguments.

**Argument 1: The problem is integrative.** The user's difficulty is not a lack of individual models. It is the lack of a workflow that connects them. A platform that combines the models addresses the actual problem, while a standalone tool addresses only a part of it.

**Argument 2: Context improves interpretation.** A transcript, a sound event, a music estimate, and an acoustic feature become more useful when they are considered together. Gemini can interpret the combination, and the risk assessment can weigh the signals against one another. This is the core technical idea of AudioMind.

**Argument 3: Safety requires explanation and control.** An emergency assessment that cannot explain itself is difficult to trust. A notification workflow that cannot be tested safely is difficult to operate. The integrated platform can provide both explanation and control because it owns the complete workflow.

The selected idea also has a clear boundary. It is a decision-support and monitoring prototype, not a certified emergency response system. This boundary is stated in the interface and in the report so that users do not overestimate the system's role.

## 4.5 Key Features

The key features of the selected concept are listed below and mapped to the modules described in Chapter 9.

**1. Audio upload and microphone recording.** The user can provide audio through a file or a browser recording. The input is validated and stored for processing.

**2. Multi-format decoding and normalization.** FFmpeg, soundfile, librosa, and pydub form a fallback chain. The audio is normalized to WAV and prepared for analysis.

**3. Acoustic analysis.** BPM, harmonic ratio, spectral centroid, frequency bands, and energy characteristics describe the recording.

**4. Speech recognition.** Whisper `whisper-base` produces a transcript. Hallucination filtering and repetition detection remove common meaningless patterns. An AssemblyAI fallback is available in the implementation.

**5. Speaker analysis.** MFCC features, agglomerative clustering, and silhouette analysis estimate the number of speakers and produce speaker segments.

**6. Sound event classification.** AST classifies 527 AudioSet categories using full-audio and sliding-window analysis, with a window of approximately two seconds and a hop of approximately one second.

**7. Music analysis.** HPSS, BPM, chroma, key estimation, and genre heuristics describe the musical content and support the mitigation logic.

**8. Source separation.** HT-Demucs produces two-stem or four-stem outputs, including vocals, drums, bass, and other.

**9. Contextual understanding.** Gemini 2.0 Flash produces a scene description, sound interpretation, emergency assessment, and summary.

**10. Explainable emergency risk assessment.** The system produces a score from 0 to 100, a severity level, risk factors, evidence, reasoning, and a recommended response.

**11. Multi-channel notifications.** Email, SMS, and voice calls are supported through SMTP/Gmail and Twilio, with Medical, Police, and Fire/Rescue categories.

**12. Simulation and live modes.** Simulation logs actions without sending real messages. Live mode uses configured providers.

**13. Analysis history and export.** Results are stored in SQLite and can be reviewed and exported.

**14. Authentication and settings.** Registration, login, sessions, profile, password reset, OTP verification, and user settings protect access and allow configuration.

TABLE: 4.2 | Key features of AudioMind and their module mapping

| Feature | Primary module | User-facing result |
|---|---|---|
| Audio upload and recording | Audio Input | A file or recording ready for analysis |
| Decoding and normalization | Audio Preprocessing | Normalized WAV and acoustic features |
| Speech recognition | Speech Recognition | Transcript with filtering |
| Speaker analysis | Speaker Analysis | Speaker count and segments |
| Sound event classification | Sound Event Detection | Labeled events with time ranges |
| Music analysis | Music Analysis | Tempo, key, chroma, and genre information |
| Source separation | Source Separation | Vocals, drums, bass, and other stems |
| Contextual understanding | Gemini Context Analysis | Scene description and summary |
| Risk assessment | Emergency Risk Assessment | Score, severity, factors, evidence, reasoning, response |
| Notifications | Notification | Email, SMS, or voice message |
| History and export | Report and History | Stored and exportable reports |
| Authentication and settings | Authentication | Secure access and configuration |

## 4.6 Final Concept

The final concept is a context-aware audio intelligence and emergency detection platform that treats a recording as a situation to be understood rather than a file to be transcribed. The platform accepts audio, analyses its multiple dimensions, interprets the combination, assesses risk, and supports a controlled response. It presents the result as a report that can be read by a non-specialist and inspected by a reviewer.

The concept can be summarized in four verbs: analyse, understand, assess, and alert. Analyse refers to the extraction of speech, speakers, sound events, music, acoustic features, and sources. Understand refers to the contextual interpretation produced by Gemini. Assess refers to the multi-signal risk score and severity. Alert refers to the notification workflow. These four capabilities are connected by a shared report and a shared history.

FIGURE: 4.1 | images/figure_4_1.png | Final concept map for AudioMind

Figure 4.1 presents the final concept map. The left column lists user needs: a unified view, a trustworthy output, fast situational awareness, and safety with escalation. The centre column shows the four AudioMind capabilities: analyse, understand, assess, and alert. The right column lists the outcomes: a contextual report, explainable risk, multi-channel alerts, and searchable history.

The concept map makes the relationship between needs and capabilities explicit. The unified view need is addressed by the analyse capability, which brings speech, speakers, events, music, and sources together. The trustworthy output need is addressed by the understand and assess capabilities, which provide context and evidence. The fast situational awareness need is addressed by the progress display and the severity levels. The safety and escalation need is addressed by the alert capability and the notification workflow.

The map also shows that the outcomes are not separate products. The contextual report, the explainable risk, the multi-channel alert, and the searchable history are different views of the same analysis. This is the central design idea of AudioMind: a single analysis produces a report, a risk assessment, a notification decision, and a history record, all linked by the same evidence.

The final concept is intentionally bounded. It does not attempt to provide continuous real-time monitoring, a mobile application, or a certified emergency response. It focuses on recorded or uploaded audio, a job-based analysis workflow, an explainable assessment, and a controlled notification path. This focus makes the project achievable and keeps the evaluation honest.

[[PAGEBREAK]]

# CHAPTER 5 – REQUIREMENT ANALYSIS

## 5.1 Introduction

Requirement analysis translates the problem definition and the selected concept into a set of capabilities that the system must provide. The requirements in this chapter are derived from the AudioMind project documentation, the intended user workflow, and the technologies used in the implementation. They are not the result of a formal stakeholder workshop or a statistically representative survey. Where a requirement depends on a configuration choice, such as the SMTP or Twilio credentials, the dependency is stated explicitly.

The requirements are organized into functional requirements, non-functional requirements, hardware requirements, software requirements, and system constraints. Each functional requirement has an identifier, a description, and a priority. Each non-functional requirement has an identifier, a quality attribute, and a qualitative target. The chapter ends with a requirement summary that maps the requirements to the modules described in Chapter 9.

The requirements use the word “shall” for mandatory behaviour and “should” for desirable behaviour. The priorities are High, Medium, and Low. A High priority requirement is necessary for the documented workflow. A Medium priority requirement improves the workflow or the user experience. A Low priority requirement is useful but not essential for the current implementation.

## 5.2 Functional Requirements

The functional requirements describe what the system must do. They cover authentication, audio input, preprocessing, analysis, contextual understanding, risk assessment, notifications, history, export, and settings.

TABLE: 5.1 | Functional requirements of AudioMind

| ID | Requirement | Description | Priority |
|---|---|---|---|
| FR-01 | User registration | The system shall allow a new user to create an account with the required credentials and profile information. | High |
| FR-02 | User login | The system shall authenticate a registered user and create a session. | High |
| FR-03 | Session management | The system shall maintain an authenticated session for approximately twenty-four hours and shall reject requests without a valid session. | High |
| FR-04 | Profile management | The system shall allow a user to view and update profile information. | Medium |
| FR-05 | Password reset and OTP | The system shall support password reset and OTP verification as documented. | Medium |
| FR-06 | User settings | The system shall allow a user to configure application and notification preferences. | Medium |
| FR-07 | Audio upload | The system shall accept an audio file uploaded by an authenticated user. | High |
| FR-08 | Microphone recording | The system shall allow an authenticated user to record audio through the browser microphone. | High |
| FR-09 | Audio decoding | The system shall decode supported audio formats using a fallback chain of FFmpeg, soundfile, librosa, and pydub. | High |
| FR-10 | Audio normalization | The system shall convert the decoded audio into a normalized WAV representation for analysis. | High |
| FR-11 | Acoustic analysis | The system shall extract acoustic features including BPM, harmonic ratio, spectral centroid, frequency bands, and energy characteristics. | High |
| FR-12 | Speech recognition | The system shall transcribe speech using OpenAI Whisper with the `whisper-base` model. | High |
| FR-13 | Transcript filtering | The system shall detect and remove common hallucination patterns and repeated meaningless transcription patterns. | High |
| FR-14 | Speech recognition fallback | The implementation shall support an AssemblyAI fallback when the primary speech recognition path is unavailable. | Medium |
| FR-15 | Speaker analysis | The system shall estimate the number of speakers and produce speaker segments using MFCC features, agglomerative clustering, and silhouette analysis. | High |
| FR-16 | Sound event classification | The system shall classify sound events using the AST model over the 527 AudioSet categories. | High |
| FR-17 | Sliding-window analysis | The system shall support full-audio and sliding-window sound event analysis with a window of approximately two seconds and a hop of approximately one second. | High |
| FR-18 | Music analysis | The system shall perform HPSS, tempo and BPM estimation, chroma analysis, key estimation, and genre heuristics. | High |
| FR-19 | Source separation | The system shall separate audio using HT-Demucs into two-stem or four-stem outputs. | High |
| FR-20 | Contextual understanding | The system shall use Gemini 2.0 Flash to produce a scene description, sound interpretation, emergency assessment, and summary. | High |
| FR-21 | Emergency risk assessment | The system shall produce a risk score from 0 to 100, a severity level, risk factors, supporting evidence, reasoning, and a recommended response. | High |
| FR-22 | Notification dispatch | The system shall support email, SMS, and voice notifications through SMTP/Gmail and Twilio. | High |
| FR-23 | Notification modes | The system shall support simulation mode, which logs actions without sending messages, and live mode, which uses configured providers. | High |
| FR-24 | Emergency categories | The system shall support Medical, Police, and Fire/Rescue emergency categories. | High |
| FR-25 | Job tracking | The system shall create an analysis job, track its status, and expose progress to the frontend. | High |
| FR-26 | Analysis report | The system shall assemble the stage outputs into a structured analysis report. | High |
| FR-27 | History | The system shall store analysis results and emergency events for later review. | High |
| FR-28 | Export | The system shall allow the user to export analysis results. | Medium |
| FR-29 | Waveform and timeline | The frontend shall display an audio waveform and a multi-track timeline. | Medium |
| FR-30 | Separated stem access | The system shall store separated stems and make them available as static resources. | Medium |

The functional requirements are deliberately broad enough to cover the documented workflow without inventing features that are not supported. For example, FR-14 describes the AssemblyAI fallback as part of the implementation, but the report does not claim that the fallback is exercised in every test. FR-28 describes export as a capability, but the testing chapter notes that complete CSV export tests are not documented.

The priority assignments reflect the dependency structure of the system. Authentication and audio input are High because no analysis can begin without them. The analysis stages are High because they produce the core report. Notifications are High because they are part of the safety workflow. History and export are High and Medium respectively because they support review and reporting. Waveform and timeline display are Medium because they improve the user experience but are not required for the backend analysis.

## 5.3 Non-Functional Requirements

The non-functional requirements describe the qualities of the system. They are qualitative because the project documentation does not record quantitative performance targets or measurements. The report does not invent latency, throughput, accuracy, or availability figures.

TABLE: 5.2 | Non-functional requirements of AudioMind

| ID | Quality attribute | Requirement | Qualitative target |
|---|---|---|---|
| NFR-01 | Security | The system shall protect user credentials and sessions. | Passwords are hashed with PBKDF2-HMAC-SHA256 and approximately 100,000 iterations; sessions expire after approximately twenty-four hours. |
| NFR-02 | Secret management | The system shall keep API keys and provider credentials out of the frontend. | Configuration is supplied through environment variables. |
| NFR-03 | Privacy | The system should limit access to audio, transcripts, and analysis results to authenticated users. | Session-based access control and server-side storage. |
| NFR-04 | Usability | The interface should present a complex analysis in a readable, layered form. | Summary first, then transcript, timeline, events, music, sources, context, and risk. |
| NFR-05 | Responsiveness | The interface should provide feedback while a long-running job is processing. | Job tracking and progress display. |
| NFR-06 | Reliability | The system should handle common failures gracefully. | Decoding fallbacks, speech recognition fallback, and job error reporting. |
| NFR-07 | Maintainability | The backend should organize analysis logic into service modules. | Approximately ten specialized service modules in addition to the main application file. |
| NFR-08 | Portability | The application should run in a standard Python and Node.js environment. | FastAPI, Uvicorn, React, and Vite with documented development commands. |
| NFR-09 | Compatibility | The frontend should work in a modern desktop browser. | React 19 and Vite 8 build output. |
| NFR-10 | Explainability | The emergency assessment should expose its reasoning. | Risk factors, evidence, reasoning, and recommended response. |
| NFR-11 | Auditability | The system should retain a record of analyses and emergency events. | Seven SQLite tables covering users, sessions, audio, jobs, results, events, and settings. |
| NFR-12 | Safety | The system should not send live notifications by default. | Simulation mode logs actions without contacting providers. |
| NFR-13 | Scalability | The system should support the documented job-based workflow. | SQLite and FastAPI BackgroundTasks are suitable for the project scale, with known limits. |
| NFR-14 | Testability | The system should expose testable API categories and a simulation path. | Authentication, end-to-end, pipeline, and SMTP simulation tests. |

The non-functional requirements reveal an important tension. The system is designed to be usable and explainable, but it is also a prototype with limited scalability. SQLite and FastAPI BackgroundTasks are appropriate for a single-instance deployment, but they are not a substitute for a production task queue or a distributed database. The report treats this as a documented limitation rather than a hidden assumption.

The security requirements are similarly bounded. PBKDF2-HMAC-SHA256 with approximately 100,000 iterations is a documented password storage choice. Session-based authentication and environment variables are documented. The project does not document multi-factor authentication, rate limiting, a formal secrets manager, or a complete data retention policy. These gaps are recorded in Chapter 12 and in the future enhancements in Chapter 13.

## 5.4 Hardware Requirements

The project documentation does not specify exact hardware models, processor generations, memory sizes, or storage capacities. The hardware requirements are therefore expressed as capability needs rather than as fixed specifications. Table 5.3 describes a typical development and demonstration environment. The actual deployment on Render.com depends on the provider's instance configuration.

TABLE: 5.3 | Hardware requirements expressed as capability needs

| Requirement area | Typical development need | Notes |
|---|---|---|
| Processor | A modern multi-core CPU | Deep learning inference and audio decoding benefit from multiple cores. |
| Memory | Sufficient RAM to load the selected models and process audio | The exact requirement depends on the model runtime and the audio length; it is not documented as a fixed value. |
| Storage | Space for the application, models, uploaded audio, separated stems, and the SQLite database | The database file is `audio_intelligence.db`; uploads and separated stems are stored as static resources. |
| Audio input | A microphone for browser recording | File upload does not require a microphone. |
| Display | A standard desktop display | The interface is a web application designed for a desktop browser. |
| Network | Internet access for model downloads, Gemini API calls, and notification providers | Live notifications require access to SMTP and Twilio endpoints. |
| Server | A hosting instance capable of running the Python backend | The documented deployment uses Render.com. |

The absence of fixed hardware specifications is not a gap in the report; it reflects the documentation. A production deployment would need a capacity plan based on audio length, concurrency, model loading, and provider limits. The project documentation does not record such a plan, so the report does not invent one.

## 5.5 Software Requirements

The software requirements list the platforms, languages, libraries, and services used by the system. The versions are stated where the project documentation provides them. Where a version is not documented, the report says so rather than guessing.

TABLE: 5.4 | Software requirements for AudioMind

| Category | Software | Role in AudioMind | Documented version or note |
|---|---|---|---|
| Operating system | Windows, Linux, or a compatible server environment | Development and deployment | The project documentation does not mandate a specific operating system. |
| Frontend runtime | Node.js and npm | Build and development tooling for the React application | Required for Vite and React development. |
| Frontend framework | React | User interface | React 19 |
| Frontend build tool | Vite | Development server and production build | Vite 8 |
| Frontend icons | lucide-react | Interface icons | Documented dependency |
| Frontend styling | Vanilla CSS | Custom design system | Approximately 1,574 lines |
| Backend language | Python | Server-side application and AI pipeline | Version not specified in the project documentation |
| Backend framework | FastAPI | API routes and application structure | Documented dependency |
| ASGI server | Uvicorn | Running the FastAPI application | Documented dependency |
| Data validation | Pydantic | Request and response models | Documented dependency |
| Environment configuration | python-dotenv | Loading environment variables | Documented dependency |
| Database | SQLite | Persistent storage | File-based database `audio_intelligence.db` |
| Database library | aiosqlite | Asynchronous SQLite access | Documented dependency |
| Audio decoding | FFmpeg, soundfile, librosa, pydub | Format decoding and audio processing | Fallback chain documented |
| Speech recognition | OpenAI Whisper | Speech-to-text | `whisper-base` |
| Speech recognition fallback | AssemblyAI | Alternative transcription path | Documented in the implementation |
| Sound event classification | Audio Spectrogram Transformer | Sound event detection | `ast-finetuned-audioset-10-10-0.4593` |
| Sound taxonomy | AudioSet | 527 sound event categories | Documented taxonomy |
| Source separation | Facebook Demucs | Vocal, drum, bass, and other separation | HT-Demucs |
| Contextual understanding | Google Gemini 2.0 Flash | Scene description and interpretation | Documented model |
| Audio analysis | librosa | HPSS, BPM, chroma, key, and acoustic features | Documented library |
| Audio I/O | soundfile | Reading and writing audio | Documented library |
| Machine learning | scikit-learn | MFCC clustering and silhouette analysis | Documented library |
| Email | SMTP / Gmail | Email notifications | Documented provider |
| SMS | Twilio | SMS notifications | Documented provider |
| Voice | Twilio Voice | Voice call notifications | Documented provider |
| Deployment | Render.com | Backend hosting | Documented deployment |
| Browser | Modern desktop browser | Frontend access | Specific browser versions are not documented |

The software requirements show that the project combines a conventional web stack with a scientific Python stack. The frontend is responsible for input, progress, visualization, and reporting. The backend is responsible for authentication, job management, model orchestration, persistence, and notifications. The separation is important because the models and credentials remain on the server.

## 5.6 System Constraints

The system constraints describe the boundaries within which the implementation operates. Some constraints are technical; others are related to safety, privacy, or project scope.

TABLE: 5.5 | System constraints and their implications

| Constraint | Description | Implication |
|---|---|---|
| Model size and runtime | Whisper, AST, and Demucs are deep learning models that require memory and processing time. | The system uses a job-based workflow rather than synchronous processing. |
| Provider quotas | Gemini, SMTP, and Twilio depend on external services and credentials. | Live analysis and notification require valid configuration and network access. |
| SQLite concurrency | SQLite is a file-based database with limited write concurrency. | The design is suitable for a single-instance prototype, not a high-concurrency service. |
| BackgroundTasks | FastAPI BackgroundTasks run work in the application process. | Large-scale or long-running workloads would need a dedicated task queue. |
| Browser microphone permission | Microphone recording depends on browser permissions and a secure context. | The user must grant permission; recording may not work in every environment. |
| Audio format variability | Files may use different codecs, sample rates, and channel layouts. | The decoding fallback chain and normalization are required. |
| Unknown speaker count | The number of speakers is not known in advance. | Speaker analysis must estimate the count and may be uncertain. |
| Transcript hallucinations | Speech models can produce text in silence or noise. | Filtering is required, and the transcript should be reviewed. |
| Emergency ambiguity | Sounds and phrases can have multiple meanings. | The risk assessment must combine signals and expose evidence. |
| No certified validation | The system has not been clinically or operationally certified. | It must be presented as decision support, not as an emergency service. |
| Secret protection | API keys and provider credentials are sensitive. | Environment variables and server-side access are required. |
| Deployment scope | The documented backend deployment is on Render.com; the frontend deployment URL is not documented. | The report distinguishes the backend API from a public frontend. |

The constraints are not merely limitations; they shape the design. The job-based workflow exists because model inference is not instantaneous. The simulation mode exists because live notifications have real consequences. The explainable risk assessment exists because emergency ambiguity cannot be resolved by a single label. The report treats these constraints as design inputs rather than as afterthoughts.

## 5.7 Requirement Summary

Table 5.6 summarizes the requirements by area and maps them to the modules described in Chapter 9. The mapping is intended to show that every major requirement has an implementation home.

TABLE: 5.6 | Requirement summary and module mapping

| Requirement area | Representative requirements | Primary modules |
|---|---|---|
| Authentication and access | FR-01 to FR-06, NFR-01, NFR-02 | Authentication Module |
| Audio input | FR-07, FR-08, NFR-09 | Audio Input Module |
| Preprocessing | FR-09 to FR-11, NFR-06 | Audio Preprocessing Module |
| Speech | FR-12 to FR-14 | Speech Recognition Module |
| Speakers | FR-15 | Speaker Analysis Module |
| Sound events | FR-16, FR-17 | Sound Event Detection Module |
| Music | FR-18 | Music Analysis Module |
| Source separation | FR-19, FR-30 | Source Separation Module |
| Context | FR-20 | Gemini Context Analysis Module |
| Risk assessment | FR-21, NFR-10 | Emergency Risk Assessment Module |
| Notifications | FR-22 to FR-24, NFR-12 | Notification Module |
| Job tracking and report | FR-25, FR-26, FR-29 | Report and History Module; backend job services |
| History and export | FR-27, FR-28, NFR-11 | Report and History Module; database |
| Usability and reliability | NFR-04, NFR-05, NFR-06 | Frontend; backend error handling |
| Security and privacy | NFR-01 to NFR-03 | Authentication Module; configuration |
| Scalability and testability | NFR-13, NFR-14 | Architecture; testing |

The requirement summary confirms that the system is broad but coherent. The requirements are not a random feature list; they follow the user's path from authentication to audio input, analysis, context, risk, notification, and history. The modules in Chapter 9 are organized around the same path.

The summary also identifies the areas where the documentation is incomplete. Quantitative performance targets are not specified. The frontend deployment URL is not documented. The exact database schema is not provided. These gaps do not prevent the requirements from being useful, but they limit the precision of the evaluation. Chapter 11 and Chapter 12 discuss the implications.

[[PAGEBREAK]]

# CHAPTER 6 – TECHNOLOGY STACK

## 6.1 Frontend Technologies

The frontend is the user-facing part of AudioMind. It is responsible for authentication screens, audio upload and microphone recording, analysis progress, waveform display, the multi-track timeline, the analysis report, emergency information, history, export, and settings. The frontend is built with React 19, Vite 8, lucide-react, and a custom Vanilla CSS design system.

**React 19.** React is a JavaScript library for building user interfaces from reusable components. AudioMind uses React 19 to organize the application into approximately twelve components. React's component model is a good fit for the workflow because the interface has distinct states: unauthenticated, authenticated, input, processing, report, emergency, history, and settings. Each state can be represented by a component or a composition of components, and the interface can update when the analysis job progresses. React also supports the interactive elements of the application, such as the recording controls, the timeline, and the report panels.

**Vite 8.** Vite is a frontend build tool and development server. It provides fast development startup, hot module replacement, and a production build. AudioMind uses Vite 8 to develop the React application on port 5173 and to produce the static frontend build. The production build is a set of static assets that can be served by a web server or a static hosting service. Vite's configuration is intentionally lightweight; the project documentation does not describe a complex plugin ecosystem.

**lucide-react.** lucide-react is an icon library for React. AudioMind uses it for interface icons such as upload, microphone, play, pause, alert, history, settings, and export. Icons improve scanability in a dense interface, especially in the timeline and emergency panels. The library provides a consistent visual language without requiring custom SVG assets for every action.

**Vanilla CSS.** AudioMind uses a custom Vanilla CSS design system rather than a component framework such as Tailwind or a UI kit. The design system is approximately 3,081 lines and defines the layout, typography, colors, cards, buttons, panels, timeline styles, progress indicators, print styles, and responsive behaviour. A custom design system gives the project control over the visual identity and avoids the overhead of a larger dependency. It also means that the styling is maintained directly in the project, which is appropriate for a focused application.

The frontend communicates with the backend through HTTP requests. It sends credentials, audio files, recording data, job identifiers, and settings, and it receives JSON responses. The API base defaults to the relative path `/api`, so the same build works behind the Vite development proxy and behind the FastAPI single-server deployment. It can be overridden with `VITE_API_BASE` when the frontend is hosted separately. The frontend polls job status while an analysis is running, which is a deliberate design choice for a job-based prototype.

## 6.2 Backend Technologies

The backend is the application layer that receives requests, authenticates users, stores data, runs the analysis pipeline, and dispatches notifications. It is built with Python, FastAPI, Uvicorn, Pydantic, aiosqlite, and a set of specialized service modules.

**Python.** Python is the implementation language for the backend and the AI pipeline. The tested environment uses Python 3.14 on Windows, and the project recommends Python 3.11 or newer. Python provides access to the scientific and audio ecosystem used by the project: NumPy, soundfile, optional Whisper, AST, Demucs, Gemini, and librosa integrations, and the standard-library audio and networking modules. The backend is organized into a main application file of approximately 966 lines, 34 route handlers, and eleven specialized service modules.

**FastAPI.** FastAPI is a modern Python web framework for building APIs. It provides route decorators, request validation, dependency injection, automatic documentation, and asynchronous request handling. AudioMind uses FastAPI to expose 34 route handlers across authentication, profile, user settings, audio intelligence, analysis jobs, history, export, emergency alerts, and notifications. FastAPI's integration with Pydantic makes it possible to define request models and to validate incoming data. Its asynchronous support is useful for database access through aiosqlite and for coordinating long-running analysis work.

**Uvicorn.** Uvicorn is an ASGI server that runs the FastAPI application. The development command is `python -m uvicorn backend.main:app --reload --port 8000`. The `--reload` flag restarts the server when files change. Uvicorn accepts HTTP connections, forwards requests to FastAPI, and returns responses. The project does not claim a production hosting provider or a public deployment URL.

**Pydantic.** Pydantic is a data validation library for Python. It is used to define the shape of request data, validate types and value constraints, and serialize models to JSON. In AudioMind, Pydantic supports the authentication payloads, profile updates, settings, job creation, notification requests, and password-reset flows. Validation at the application boundary reduces the risk of malformed data reaching the database or the pipeline.

**Environment configuration.** Configuration is read from environment variables through `backend/config.py`; the project does not depend on python-dotenv. The settings object covers database and directory paths, session lifetime, upload limits, AI mode, model names, API keys, SMTP settings, Twilio credentials, CORS origins, and demo/debug flags. `.env.example` documents every supported variable. Keeping credentials in the process environment rather than in source code or the frontend is a basic security requirement.

**Specialized service modules.** The backend contains eleven specialized service modules: audio, speech, speakers, sound events, music, separation, context, risk, notifications, signals, and pipeline orchestration. These modules separate concerns and each one records which engine actually ran. The main application file coordinates routes, persistence, and job workflow. The service-module structure improves maintainability, although the main file remains relatively large and is a documented refactoring opportunity.

## 6.3 Database Technologies

**SQLite.** SQLite is a file-based relational database engine. AudioMind uses SQLite because it is lightweight, requires no separate database server, and is easy to deploy with a Python application. The database file is `audio_intelligence.db`. The database contains seven main tables: users, sessions, audio_records, jobs, analysis_results, emergency_events, and user_settings. SQLite is appropriate for a single-instance prototype and for the project's data volume. It is not designed for high-concurrency write workloads, and the report treats this as a documented limitation.

**aiosqlite.** aiosqlite is an asynchronous wrapper around SQLite. It allows the FastAPI backend to perform database operations without blocking the event loop. AudioMind uses aiosqlite for queries and updates related to users, sessions, audio records, jobs, analysis results, emergency events, and settings. The asynchronous interface is important because the backend also coordinates long-running model inference and external API calls. The project documentation does not describe a formal migration framework; instead, the implementation contains inline schema migration checks for existing columns.

The database design is discussed in Chapter 8. At this point, it is enough to note that SQLite and aiosqlite provide a simple persistence layer that matches the project's scale and deployment model.

## 6.4 AI and Audio Technologies

The AI and audio technologies are the core of AudioMind. They transform a raw recording into speech, speaker segments, sound events, music information, separated sources, and contextual understanding.

**OpenAI Whisper (`whisper-base`).** Whisper is a speech recognition model that converts audio into text. AudioMind uses the `whisper-base` variant, which is a smaller and faster version of the model family. The choice is appropriate for a project that needs to run speech recognition alongside several other models. Whisper produces a transcript and segment timestamps. The system applies hallucination filtering, repetition detection, and removal of common meaningless transcription patterns. An AssemblyAI fallback is also available in the implementation.

Whisper is effective for clear speech, but it can produce unreliable output in silence, music, or heavy noise. The filtering layer is therefore an important part of the speech recognition module. The report does not claim a specific word error rate or accuracy, because no such measurement is documented.

**Audio Spectrogram Transformer (AST).** AST is a transformer-based model for audio classification. It operates on spectrogram patches and has been fine-tuned for AudioSet classification. AudioMind uses the model `ast-finetuned-audioset-10-10-0.4593`. The model classifies sound events into the AudioSet taxonomy, which contains 527 categories. The system performs full-audio analysis and sliding-window analysis. The window size is approximately two seconds and the hop size is approximately one second. The categories are grouped into emergency, human, music, nature, and vehicle categories for presentation and risk assessment.

AST provides a broad vocabulary of sound events, including alarms, screams, glass breaking, gunshots, vehicles, music, and natural sounds. The model's output is a set of labels with confidence values. The system uses the labels as evidence, not as a definitive diagnosis. A label such as “scream” can occur in a film or a song, which is why the contextual and risk stages consider other signals.

**AudioSet.** AudioSet is a large-scale ontology of sound events. It provides the 527 categories used by the AST model. The taxonomy is useful because it covers a wide range of everyday sounds and because it is widely used in audio research. AudioMind uses the taxonomy to organize sound events into categories and to identify emergency-related labels. The report does not claim that every AudioSet category is equally relevant to emergency detection; the system uses the taxonomy as a vocabulary, not as a risk model.

**Facebook Demucs (HT-Demucs).** Demucs is a source separation model family. AudioMind uses HT-Demucs to separate a mixture into two stems or four stems. The four-stem output includes vocals, drums, bass, and other. The two-stem output provides a simpler separation. The separated stems are stored as static resources under `/separated` and can be accessed by the frontend. Source separation is useful for listening to a specific component and for understanding the structure of a dense recording.

Demucs is computationally heavier than some of the other stages. The job-based workflow allows the backend to run separation without blocking the user interface. The project documentation does not specify the exact separation quality or processing time, so the report does not claim either.

**Google Gemini 2.0 Flash.** Gemini 2.0 Flash is a multimodal large language model. AudioMind uses it for contextual understanding: scene description, sound interpretation, context understanding, emergency assessment, and summary generation. The model receives the outputs of the earlier stages, including the transcript, speaker information, sound events, music analysis, acoustic features, and source separation information. It returns a narrative interpretation that is stored in the analysis result and displayed in the report.

Gemini is not used as a standalone decision-maker. Its emergency assessment is one of several signals in the risk assessment. The system records the model's interpretation alongside the other evidence so that the user can see how the context contributed to the final score. The project documentation does not specify the exact prompt text or model parameters, so the report describes the role of the model rather than asserting implementation details that are not documented.

**librosa.** librosa is a Python library for music and audio analysis. AudioMind uses it for harmonic–percussive source separation, tempo and BPM estimation, chroma analysis, key estimation, and acoustic feature extraction. librosa provides the signal processing foundation for the music analysis module and contributes to the acoustic description of the recording. Its functions are used alongside soundfile for audio I/O and scikit-learn for clustering.

**soundfile.** soundfile is a Python library for reading and writing audio files. It is part of the decoding fallback chain and is used to read normalized audio for analysis. soundfile provides a simple interface to common audio formats and works well with NumPy arrays, which are used by librosa and the model pipelines.

**scikit-learn.** scikit-learn is a machine learning library for Python. AudioMind uses it for agglomerative clustering and silhouette analysis in the speaker analysis module. MFCC features are extracted from the audio, and the clustering algorithm groups segments that are likely to belong to the same speaker. Silhouette analysis helps estimate the number of speakers. scikit-learn is also a general-purpose library that supports other machine learning tasks, but the documented use in AudioMind is speaker clustering.

**FFmpeg and pydub.** FFmpeg is a command-line toolkit for audio and video processing. pydub is a Python library that provides a higher-level interface to audio manipulation. AudioMind uses FFmpeg, soundfile, librosa, and pydub as a fallback chain for decoding audio. The chain allows the system to handle formats that are not supported by a single decoder. The normalized audio is converted to WAV for the downstream models.

TABLE: 6.1 | AI and audio technologies, their roles, and documented configuration

| Technology | Role in AudioMind | Documented configuration or note |
|---|---|---|
| OpenAI Whisper | Speech-to-text transcription | `whisper-base`; hallucination and repetition filtering |
| AssemblyAI | Fallback speech recognition | Available in the implementation |
| Audio Spectrogram Transformer | Sound event classification | `ast-finetuned-audioset-10-10-0.4593` |
| AudioSet | Sound event taxonomy | 527 categories |
| Facebook Demucs | Source separation | HT-Demucs; two-stem and four-stem outputs |
| Google Gemini 2.0 Flash | Contextual understanding | Scene description, sound interpretation, emergency assessment, summary |
| librosa | Music and acoustic analysis | HPSS, BPM, chroma, key, and features |
| soundfile | Audio I/O | Part of the decoding and analysis path |
| scikit-learn | Speaker clustering | Agglomerative clustering and silhouette analysis |
| FFmpeg | Audio decoding | Part of the fallback chain |
| pydub | Audio manipulation | Part of the fallback chain |

## 6.5 Notification Technologies

**SMTP and Gmail.** SMTP is the standard protocol for sending email. AudioMind uses SMTP, with Gmail as a documented provider, to send email notifications. The backend connects to the SMTP server, authenticates with the configured credentials, and sends a message to the configured recipient. Email is useful for detailed notifications because it can include a subject, a body, and contextual information about the analysis.

**Twilio SMS.** Twilio is a cloud communications platform. AudioMind uses Twilio's SMS API to send short text messages. SMS is useful for urgent alerts because it is concise and widely available. The message can identify the emergency category and direct the recipient to the report.

**Twilio Voice.** Twilio Voice is used to place voice calls. A voice call is the most immediate of the three channels, and it can be appropriate for critical events. The system uses Twilio's voice API to initiate a call and deliver a message. The exact call flow and message content are implementation details that are not fully documented; the report describes the channel and its role.

The notification layer supports simulation and live modes. In simulation mode, the system logs the notification action without sending a real message. In live mode, it uses the configured SMTP and Twilio credentials to send email, SMS, and voice messages. The distinction is important for testing and for responsible operation.

TABLE: 6.2 | Notification channels and their characteristics

| Channel | Technology | Strength | Consideration |
|---|---|---|---|
| Email | SMTP / Gmail | Detailed message and context | May be delayed or missed |
| SMS | Twilio SMS | Concise and widely available | Limited message length |
| Voice call | Twilio Voice | Immediate and attention-grabbing | Requires a configured call flow and recipient availability |

## 6.6 Technology Integration

The technologies are not independent. They are arranged in layers, as shown in Figure 6.1.

FIGURE: 6.1 | images/figure_6_1.png | Layered technology stack of AudioMind

Figure 6.1 presents the layered technology stack of AudioMind. The presentation layer contains React 19, Vite 8, lucide-react, and Vanilla CSS. The application layer contains FastAPI, Uvicorn, Pydantic, and python-dotenv. The intelligence layer contains Whisper, AST, Demucs, Gemini 2.0 Flash, librosa, and scikit-learn. The data and delivery layer contains SQLite, aiosqlite, SMTP/Gmail, Twilio SMS, and Twilio Voice.

The layered view shows the direction of dependency. The presentation layer communicates with the application layer through HTTP and JSON. The application layer calls the intelligence layer for model inference and uses the data layer for persistence. The application layer also calls the external notification services. The credentials for the intelligence and notification services remain on the server, which is important because the frontend should not contain API keys.

The figure also shows why the project is more than a collection of models. The application layer is the orchestrator. It receives the request, validates it, creates a job, calls the services in the correct order, stores the results, and returns the report. The intelligence layer provides the analysis, but the application layer provides the workflow.

TABLE: 6.3 | Mapping of technologies to the twelve AudioMind modules

| Module | Primary technologies |
|---|---|
| Authentication | FastAPI, Pydantic, aiosqlite, PBKDF2-HMAC-SHA256, React |
| Audio Input | React, browser microphone API, FastAPI upload handling |
| Audio Preprocessing | FFmpeg, soundfile, librosa, pydub, NumPy |
| Speech Recognition | OpenAI Whisper `whisper-base`, AssemblyAI fallback |
| Speaker Analysis | librosa, MFCC, scikit-learn agglomerative clustering, silhouette analysis |
| Sound Event Detection | Audio Spectrogram Transformer, AudioSet, PyTorch model runtime |
| Music Analysis | librosa HPSS, BPM, chroma, key estimation, genre heuristics |
| Source Separation | Facebook Demucs HT-Demucs |
| Gemini Context Analysis | Google Gemini 2.0 Flash |
| Emergency Risk Assessment | Python scoring service, AST labels, transcript keywords, acoustic energy, Gemini assessment, music mitigation |
| Notification | SMTP/Gmail, Twilio SMS, Twilio Voice |
| Report and History | FastAPI, Pydantic, aiosqlite, SQLite, React |

The integration also has costs. Each model has its own dependencies, memory footprint, and failure modes. The backend must handle model loading, input preparation, output parsing, and error reporting. The project documentation describes approximately ten service modules, which suggests that the implementation separates these concerns. The main application file remains large, and the report identifies a future refactoring into router packages as a documented enhancement.

The technology stack is therefore a balance between capability and complexity. React and FastAPI provide a familiar web architecture. SQLite and aiosqlite provide simple persistence. Whisper, AST, Demucs, Gemini, librosa, and scikit-learn provide the audio intelligence. SMTP and Twilio provide the response channels. The next chapter shows how these technologies are arranged into the system architecture and the nine-stage pipeline.

[[PAGEBREAK]]

# CHAPTER 7 – SYSTEM DESIGN

## 7.1 Design Approach

AudioMind is designed as a modular, job-based web application. The design follows five principles.

**Principle 1: Separate the user interface from the intelligence.** The React frontend does not run the deep learning models. It sends audio and requests to the FastAPI backend, displays progress, and presents the results. This separation keeps model dependencies and API credentials on the server and allows the frontend to remain a relatively lightweight web application.

**Principle 2: Use a pipeline with explicit hand-offs.** The nine stages are ordered so that each stage has a clear input and output. The output of preprocessing feeds speech recognition, speaker analysis, sound event classification, music analysis, and source separation. Their outputs feed contextual understanding. The contextual understanding and the earlier signals feed the risk assessment. The risk assessment feeds the report and, when required, the notification workflow.

**Principle 3: Treat the analysis as a job.** Deep learning inference takes time. The backend creates a job, runs the pipeline, updates the job status, and stores the result. The frontend polls the job status and displays progress. This design avoids a single long-lived HTTP request and gives the user feedback while the analysis is running.

**Principle 4: Make the risk assessment explainable.** The risk assessment is not a single classifier output. It combines emergency-related AST labels, distress-related transcript keywords, acoustic energy, the Gemini assessment, and music-related mitigation factors. It produces a score, severity, factors, evidence, reasoning, and a recommended response. The design makes the basis of the assessment visible to the user.

**Principle 5: Default to safe notification behaviour.** The system supports simulation mode, which logs notification actions without contacting providers. Live mode requires configured credentials. This design allows the workflow to be tested without sending real messages and reinforces the decision-support role of the system.

## 7.2 Overall System Architecture

The overall architecture has five layers: the client layer, the application layer, the intelligence layer, the data layer, and the external services layer. Figure 7.1 presents the architecture.

FIGURE: 7.1 | images/figure_7_1.png | Overall system architecture of AudioMind

Figure 7.1 presents the overall system architecture of AudioMind. The client layer is a React 19 and Vite 8 application with views for upload and recording, progress, report, history, and settings. The application layer is a FastAPI and Uvicorn backend with approximately thirty-one route handlers. It contains services for authentication and sessions, audio, job management, pipeline orchestration, report and history, and notifications.

The intelligence layer contains Whisper for speech recognition, AST for sound events, Demucs for source separation, Gemini 2.0 Flash for contextual understanding, and librosa and scikit-learn for music analysis and speaker clustering. The data layer contains SQLite with the `audio_intelligence.db` database, the `/uploads` directory for audio files, and the `/separated` directory for separated stems. The external services layer contains SMTP/Gmail for email, Twilio SMS, and Twilio Voice.

The arrows in Figure 7.1 show the main interactions. The client communicates with the application layer through REST and JSON. The application layer calls the intelligence layer for model inference, the data layer for persistence, and the external services layer for notifications. The separation of layers allows the system to replace a model, a database, or a notification provider without redesigning the entire application.

The architecture also shows the trust boundary. The client never receives the Gemini API key, the SMTP password, or the Twilio credentials. Those values are held in the backend environment and used by the application layer. The client receives only the data it needs to display. This is a basic but important security property.

TABLE: 7.1 | Architectural components and their responsibilities

| Layer | Component | Responsibility |
|---|---|---|
| Client | React application | Authentication screens, upload and recording, progress, report, timeline, emergency panel, history, export, settings |
| Application | Authentication and session service | Registration, login, session validation, profile, password reset, OTP, settings |
| Application | Audio service | Upload handling, recording storage, metadata, static resource access |
| Application | Job manager | Job creation, status, progress, error reporting |
| Application | Pipeline orchestrator | Invocation of the nine stages in order and assembly of the result |
| Application | Report and history service | Retrieval of analysis results, history, and export |
| Application | Notification service | Simulation and live dispatch through email, SMS, and voice |
| Intelligence | Whisper | Speech-to-text transcription |
| Intelligence | AST | Sound event classification |
| Intelligence | Demucs | Source separation |
| Intelligence | Gemini 2.0 Flash | Contextual understanding and emergency interpretation |
| Intelligence | librosa and scikit-learn | Music analysis, acoustic features, MFCC clustering, and silhouette analysis |
| Data | SQLite and aiosqlite | Persistence of users, sessions, audio records, jobs, results, events, and settings |
| Data | `/uploads` and `/separated` | Storage of uploaded audio and separated stems |
| External | SMTP/Gmail, Twilio SMS, Twilio Voice | Delivery of notifications |

## 7.3 Data Flow Design

The data flow diagram in Figure 7.2 shows how data moves between the user, the AudioMind process, the data stores, and the notification providers. It is a level-0 view: the entire system is represented as one process, and the data stores are shown separately.

FIGURE: 7.2 | images/figure_7_2.png | Data flow diagram of AudioMind

Figure 7.2 presents the data flow diagram of AudioMind. The user interacts with the system through the browser, supplying audio, credentials, and queries, and receiving progress and reports. The AudioMind process validates the request, stores the audio and metadata, creates a job, runs the analysis, stores the results, and retrieves them for the report.

The data stores are shown on the right. D1 holds users and sessions. D2 holds audio records. D3 holds jobs. D4 holds analysis results. D5 holds emergency events. D6 holds user settings. The process reads from and writes to these stores through the data layer. The notification providers are shown as an external entity. The process sends alerts to the providers and receives delivery status when the provider responds.

The diagram separates the user's data from the system's internal state. The user supplies audio and credentials, but the system decides how to store the audio, how to represent the job, and how to structure the analysis result. The data stores are logical: the actual schema is described in Chapter 8. The diagram is intended to show the flow of information, not the exact table columns.

The data flow has several important properties. First, the audio record is created before the job, so the job can refer to the audio. Second, the job is updated as the pipeline progresses, so the frontend can display status. Third, the analysis result is stored separately from the job, so the report can be retrieved without re-running the pipeline. Fourth, the emergency event is stored separately from the analysis result, so the notification status can be tracked. Fifth, the user settings are read when a notification is dispatched, so the system can respect the configured mode and channels.

## 7.4 Nine-Stage AI Pipeline

The nine-stage pipeline is the core of AudioMind. Figure 7.3 presents the stages grouped into perception, understanding, and decision and action.

FIGURE: 7.3 | images/figure_7_3.png | Nine-stage AI pipeline of AudioMind

Figure 7.3 presents the nine-stage AI pipeline. The perception group contains Stage 1 (preprocessing), Stage 2 (Whisper speech recognition), Stage 3 (speaker analysis), and Stage 4 (AST sound event classification). The understanding group contains Stage 5 (music analysis), Stage 6 (source separation), and Stage 7 (Gemini contextual understanding). The decision and action group contains Stage 8 (emergency risk assessment) and Stage 9 (notification).

The grouping reflects the role of each stage. Perception stages extract information from the audio. Understanding stages interpret the content and organize it into a context. Decision and action stages convert the understanding into a risk assessment and a response. The stages are numbered to show the execution order, but the grouping shows that the pipeline is not a flat sequence of equivalent steps. The early stages produce evidence; the later stages interpret and act on that evidence.

The pipeline is also iterative in a limited sense. If the transcript is poor, the user can inspect the separated vocals to hear the speech more clearly. If a sound event is ambiguous, the user can compare it with the context and the timeline. The pipeline itself runs once per job, but the report allows the user to revisit the evidence.

TABLE: 7.2 | Inputs, processing, and outputs of the nine pipeline stages

| Stage | Input | Processing | Output | Depends on |
|---|---|---|---|---|
| 1. Preprocessing and acoustic analysis | Uploaded or recorded audio | Decode with FFmpeg, soundfile, librosa, or pydub; normalize to WAV; extract BPM, harmonic ratio, spectral centroid, frequency bands, and energy | Normalized WAV and acoustic features | Audio input |
| 2. Whisper speech recognition | Normalized WAV | Run `whisper-base`; generate transcript and segments; filter hallucinations and repetitions; optional AssemblyAI fallback | Transcript and speech segments | Stage 1 |
| 3. MFCC speaker diarization | Normalized WAV | Extract MFCC features; agglomerative clustering; silhouette analysis; estimate speaker count | Speaker count and speaker segments | Stage 1 |
| 4. AST sound event classification | Normalized WAV | Full-audio and sliding-window analysis with approximately two-second windows and one-second hops; classify 527 AudioSet categories | Labeled sound events with time ranges and scores | Stage 1 |
| 5. Music analysis | Normalized WAV | HPSS; tempo and BPM estimation; chroma analysis; key estimation; genre heuristics | Music characteristics and acoustic interpretation | Stage 1 |
| 6. Demucs source separation | Normalized WAV | HT-Demucs two-stem or four-stem separation | Vocals, drums, bass, and other stems | Stage 1 |
| 7. Gemini contextual understanding | Outputs of Stages 1–6 | Combine transcript, speakers, events, music, acoustics, and sources; prompt Gemini 2.0 Flash | Scene description, sound interpretation, emergency assessment, summary | Stages 1–6 |
| 8. Emergency risk assessment | Outputs of Stages 1–7 | Combine emergency AST labels, distress keywords, acoustic energy, Gemini assessment, and music mitigation; compute score and severity; collect evidence and reasoning | Risk score, severity, factors, evidence, reasoning, recommended response | Stages 1–7 |
| 9. Notification dispatch | Risk assessment and user settings | Select category and channel; simulation or live mode; send email, SMS, or voice; record result | Notification status and event log | Stage 8 and settings |

**Stage 1: Preprocessing and acoustic analysis.** The first stage prepares the audio. It decodes the input using the fallback chain, normalizes the result to WAV, and extracts acoustic features. The features include BPM, harmonic ratio, spectral centroid, frequency bands, and energy characteristics. These features serve two purposes: they describe the recording in the report, and they provide evidence for the risk assessment. For example, a sudden increase in energy may support the interpretation of a scream or a crash, while a steady harmonic profile may support the interpretation of music.

**Stage 2: Whisper speech recognition.** The second stage transcribes the speech. Whisper `whisper-base` produces text and segment timestamps. The system filters common hallucination patterns, detects repetition, and removes meaningless transcription patterns. The result is a transcript that is more readable and less likely to mislead the contextual stage. If the primary path is unavailable, the implementation supports an AssemblyAI fallback.

**Stage 3: MFCC-based speaker diarization.** The third stage estimates who is speaking. MFCC features capture the spectral envelope of the voice, which is useful for distinguishing speakers. Agglomerative clustering groups similar segments, and silhouette analysis helps estimate the number of speakers. The output is a speaker count and a set of speaker segments. The stage does not require the user to provide the number of speakers, which is important because the number is often unknown.

**Stage 4: AST sound event classification.** The fourth stage identifies sound events. AST classifies the audio into the 527 AudioSet categories. The system performs full-audio analysis and sliding-window analysis, with a window of approximately two seconds and a hop of approximately one second. The sliding window provides temporal localization: instead of saying that an alarm occurred somewhere in the recording, the system can say when it occurred. The labels are grouped into emergency, human, music, nature, and vehicle categories.

**Stage 5: Music analysis.** The fifth stage describes the musical content. HPSS separates harmonic and percussive components. Tempo and BPM estimation describe the rhythm. Chroma analysis describes the pitch content. Key estimation describes the tonal center. Genre heuristics provide a rough categorization. Music analysis is also a mitigating factor in the risk assessment: a recording that is clearly a musical performance may explain high energy or sustained harmonic content that would otherwise look alarming.

**Stage 6: Demucs source separation.** The sixth stage separates the mixture. HT-Demucs produces two-stem or four-stem outputs. The four-stem output includes vocals, drums, bass, and other. The separated stems are stored under `/separated` and can be accessed by the frontend. Source separation supports focused listening and helps the user examine a specific component of a dense recording.

**Stage 7: Gemini contextual understanding.** The seventh stage interprets the combination. Gemini 2.0 Flash receives the transcript, speaker information, sound events, music analysis, acoustic features, and source separation information. It produces a scene description, a sound interpretation, an emergency assessment, and a summary. This stage is where the pipeline moves from extraction to interpretation. The model does not replace the earlier stages; it explains what they found.

**Stage 8: Explainable emergency risk assessment.** The eighth stage converts the combined evidence into a risk assessment. It considers emergency-related AST labels, distress-related transcript keywords, acoustic energy, the Gemini assessment, and music-related mitigation factors. It produces a score from 0 to 100, a severity level, risk factors, supporting evidence, reasoning, and a recommended response. The severity levels are PEACEFUL (0–20), INFO (21–40), WARNING (41–70), and CRITICAL (71–100). The assessment is explainable because it records the signals and the reasoning behind the score.

**Stage 9: Notification dispatch.** The ninth stage acts on the assessment. It selects the emergency category (Medical, Police, or Fire/Rescue) and the notification channel. In simulation mode, it logs the action without contacting providers. In live mode, it sends email, SMS, or voice messages through SMTP/Gmail and Twilio. The result is recorded with the emergency event. The stage is conditional: if the assessment does not require a notification, the system produces the report without sending a message.

The hand-offs between stages are as important as the stages themselves. Stage 1 produces a normalized audio file and a feature set. Stages 2 to 6 consume the normalized audio and produce independent outputs. Stage 7 consumes all of those outputs. Stage 8 consumes the outputs of Stages 1 to 7. Stage 9 consumes Stage 8 and the user settings. This structure allows the pipeline to be extended: a new analysis stage could be added before Stage 7, and its output could be included in the contextual prompt and the risk assessment.

## 7.5 Frontend and Backend Interaction

The frontend and backend interact through a REST API. The frontend sends requests, and the backend returns JSON responses. Figure 7.4 presents the principal sequence for authentication, audio input, job creation, analysis, reporting, and notification.

FIGURE: 7.4 | images/figure_7_4.png | Principal frontend and backend interaction sequence

Figure 7.4 presents the principal frontend and backend interaction sequence. The user supplies credentials to the React UI. The UI sends an authentication request to FastAPI. FastAPI validates the credentials against SQLite and creates a session. The session token is returned to the UI and used for subsequent requests.

The user then uploads or records audio. The UI sends the audio and the session to FastAPI. FastAPI creates an audio record and a job in SQLite and returns a job identifier. The UI polls the job status while the backend runs the nine-stage pipeline. The pipeline returns the analysis and risk results to FastAPI, which stores them in SQLite. FastAPI returns the report to the UI. If the risk assessment requires a notification, FastAPI calls the notification service, which sends the message through the configured provider. The delivery status is recorded and returned. The UI displays the report and stores the result in history.

The sequence highlights the asynchronous nature of the workflow. The upload request does not wait for the entire analysis. It returns a job identifier, and the UI polls for progress. This design is appropriate for long-running model inference, but it also introduces the documented polling overhead. A future enhancement could replace polling with WebSockets.

TABLE: 7.3 | API categories and their responsibilities

| API category | Responsibility | Representative operations |
|---|---|---|
| Authentication | Registration, login, logout, session validation | Create account, authenticate, end session |
| Profile | User profile retrieval and update | Read profile, update profile |
| User settings | Application and notification preferences | Read settings, update settings |
| Audio intelligence | Audio upload, recording, metadata, waveform, separated stems | Submit audio, retrieve audio information, access stems |
| Analysis jobs | Job creation, status, progress, results | Create job, poll status, retrieve result |
| History | List and review previous analyses | List history, open a previous report |
| Export | Export analysis results | Download a report or data file |
| Emergency alerts | Emergency event information and status | Retrieve event, review severity and evidence |
| Notifications | Simulation and live notification actions | Send or simulate email, SMS, and voice notifications |

The API categories show that the backend is organized around resources and workflows rather than around individual models. The frontend does not call Whisper, AST, Demucs, or Gemini directly. It calls the application API, and the application layer orchestrates the models. This is an important design choice because it keeps the model interfaces private and allows the backend to change them without changing the frontend.

The frontend uses the documented production API base URL `https://final-project-s35o.onrender.com/api`. The development backend runs on port 8000, and the frontend development server runs on port 5173. The backend serves static resources from `/uploads` and `/separated`. The project documentation does not specify every endpoint path, so this report describes the API categories and operations rather than asserting exact routes.

## 7.6 Emergency Detection Workflow

The emergency detection workflow combines the outputs of the analysis stages into an explainable assessment. Figure 7.5 presents the workflow.

FIGURE: 7.5 | images/figure_7_5.png | Emergency detection and risk assessment workflow

Figure 7.5 presents the emergency detection and risk assessment workflow. The top row shows the five signal groups: AST labels, transcript cues, acoustic energy, the Gemini assessment, and music context. These signals are normalized and converted into evidence. The risk scoring stage combines them into a score from 0 to 100. The severity mapping stage converts the score into PEACEFUL, INFO, WARNING, or CRITICAL.

The figure also shows the explainability outputs. The system records risk factors, supporting evidence, reasoning, and a recommended response. These outputs are displayed in the report and stored with the emergency event. The decision diamond asks whether a notification is required. If the answer is yes, the system selects a category and channel and dispatches the notification. If the answer is no, the system produces the report only.

The workflow is deliberately multi-signal. A single AST label, a single keyword, or a single acoustic feature is not enough to determine severity. The system considers the combination and the context. For example, an alarm label combined with a distress phrase and high energy is more concerning than an alarm label in a recording that Gemini identifies as a music performance. The music context can act as a mitigating factor, but it does not automatically suppress the assessment. The final decision remains with the user.

TABLE: 7.4 | Emergency signals, their role, and their contribution to the assessment

| Signal | Source | Role in the assessment |
|---|---|---|
| Emergency-related AST labels | Stage 4 | Indicates the presence of sounds such as alarms, screams, crashes, or other emergency-related events |
| Distress-related transcript keywords | Stage 2 | Indicates language associated with help, pain, danger, or urgent requests |
| Acoustic energy | Stage 1 | Indicates sudden or sustained intensity that may support or contradict the interpretation |
| Gemini emergency assessment | Stage 7 | Provides a contextual interpretation of the combined evidence |
| Music-related mitigation | Stage 5 | Helps explain high energy or harmonic content that may come from a performance |

The severity scale is shown in Table 7.5. The score ranges are documented; the exact internal weights and thresholds used to compute the score are not specified in the project documentation. The report therefore describes the bands and the output structure without inventing weights.

TABLE: 7.5 | Emergency severity levels and risk score ranges

| Severity | Risk score range | Interpretation |
|---|---|---|
| PEACEFUL | 0–20 | No meaningful indication of emergency; the recording is consistent with a normal environment |
| INFO | 21–40 | Some signals are present but the context does not strongly indicate danger; review is optional |
| WARNING | 41–70 | Multiple signals suggest a possible emergency; review and verification are recommended |
| CRITICAL | 71–100 | Strong combined evidence of an emergency; immediate review and notification are recommended |

The assessment is explainable because it records the factors and evidence behind the score. This is important for trust and for review. A user who sees a WARNING can inspect the AST labels, the transcript, the acoustic features, and the Gemini interpretation to decide whether the assessment is plausible. A reviewer who examines the report later can see why the system reached its conclusion.

## 7.7 Notification Workflow

The notification workflow is conditional on the risk assessment and the user settings. Figure 7.6 presents the workflow.

FIGURE: 7.6 | images/figure_7_6.png | Notification dispatch workflow

Figure 7.6 presents the notification dispatch workflow. An emergency event is created from the risk assessment. The system checks the notification mode. In simulation mode, it logs the action and does not contact providers. In live mode, it selects a channel (email, SMS, or voice) and dispatches the message through the configured provider. The result is recorded in the notification status and the event log.

The workflow separates the decision to notify from the act of notification. The risk assessment determines whether a notification is required and which category is appropriate. The user settings determine the mode and the channels. The notification service handles the provider-specific details. This separation makes the system easier to test and safer to operate.

TABLE: 7.6 | Notification modes and their behaviour

| Mode | Behaviour | Requirement |
|---|---|---|
| Simulation | Logs the notification action; does not contact providers | No live provider credentials required |
| Live | Sends email, SMS, or voice messages through configured providers | Valid SMTP/Gmail and Twilio credentials and recipient settings |

The three channels serve different purposes. Email is suitable for detailed reports and non-urgent notifications. SMS is suitable for concise, urgent alerts. Voice calls are suitable for critical events that require immediate attention. The system supports Medical, Police, and Fire/Rescue categories, which help the recipient understand the nature of the event.

The notification workflow has important limitations. Delivery depends on external providers, network availability, and correct configuration. The system does not guarantee delivery, and it does not automatically contact public emergency services. The report describes the workflow as a configured notification path, not as a certified emergency response.

## 7.8 Design Decisions and Trade-offs

Several design decisions shaped the system. Each decision has a benefit and a cost.

**Monolithic main application file.** The backend main file is approximately 981 lines and contains approximately thirty-one route handlers. The benefit is that the application is easy to start and understand as a single unit. The cost is that the file is large and mixes routing, orchestration, and some service logic. The documented future enhancement is to refactor the backend into separate router packages.

**SQLite instead of a server database.** SQLite is simple, file-based, and easy to deploy. It is appropriate for a prototype and a single-instance deployment. The cost is limited write concurrency and a weaker fit for horizontal scaling. A future enhancement is to migrate to PostgreSQL.

**FastAPI BackgroundTasks instead of a task queue.** BackgroundTasks allow the backend to run work after returning a response without adding a separate worker infrastructure. The benefit is simplicity. The cost is that the work runs in the application process and may not be suitable for large-scale production workloads. A future enhancement is to use a dedicated task queue.

**Polling instead of WebSockets.** The frontend polls health and job status. The benefit is a simple request-response architecture. The cost is frequent requests and a small delay between status changes. A future enhancement is to use WebSockets for real-time progress.

**Simulation mode as the safe default.** The system supports simulation mode so that notifications can be tested without contacting real recipients. The benefit is safety and testability. The cost is that live delivery must be configured and verified separately.

**A single contextual model call.** Gemini is used as the contextual interpretation layer rather than as the sole decision-maker. The benefit is that the model's output is combined with other evidence. The cost is that the quality of the interpretation depends on the prompt and on the completeness of the inputs. The project documentation does not specify the prompt text or model parameters.

These trade-offs are appropriate for an academic project that aims to demonstrate an integrated workflow. They are not presented as production-grade choices. Chapter 12 evaluates the consequences, and Chapter 13 lists the documented future enhancements.

[[PAGEBREAK]]

# CHAPTER 8 – DATABASE DESIGN

## 8.1 Database Overview

AudioMind uses SQLite as its persistent database. The database file is `audio_intelligence.db`. The backend accesses the database through aiosqlite, which provides asynchronous access compatible with FastAPI's event loop. The database contains seven main tables: users, sessions, audio_records, jobs, analysis_results, emergency_events, and user_settings.

The database is the system of record for identity, access, audio metadata, job state, analysis results, emergency events, and user preferences. It allows the frontend to display history and allows the backend to resume or report on a job without keeping all state in memory. It also provides an audit trail for emergency events and notifications.

The project documentation names the seven tables and describes their purposes, but it does not provide the complete data definition language (DDL), exact column names, data types, indexes, or foreign-key constraints. This chapter therefore describes the logical design of each table and the relationships that follow from the documented purposes. It does not assert a column-level schema that cannot be verified. Where the report uses a field-like description, it is describing the kind of data the table must hold rather than claiming an exact column name.

The logical design is still useful. It explains why each table exists, what lifecycle it supports, and how the tables relate to one another. It also explains the design choices that are visible in the implementation: a separate sessions table, a separate jobs table, a separate analysis_results table, and a separate emergency_events table. These separations allow the system to track access, processing, analysis, and response independently.

TABLE: 8.1 | Summary of the seven AudioMind database tables

| Table | Primary purpose | Lifecycle |
|---|---|---|
| users | Stores user identity, credentials, and profile information | Created at registration; updated on profile changes |
| sessions | Stores authenticated sessions and expiry | Created at login; invalidated at logout or expiry |
| audio_records | Stores audio metadata and storage references | Created when audio is uploaded or recorded |
| jobs | Stores analysis job state and progress | Created when an analysis starts; updated during processing |
| analysis_results | Stores the structured output of the analysis pipeline | Created when the pipeline completes; read for reports and history |
| emergency_events | Stores risk assessments and notification status | Created when an emergency assessment is produced |
| user_settings | Stores user preferences and notification configuration | Created or updated when the user changes settings |

## 8.2 Table Descriptions

### 8.2.1 users

The `users` table is the identity anchor of the system. It stores the information needed to register a user, authenticate a login, and associate audio records and settings with the correct person. The logical data includes a unique user identifier, a username or email used for login, a password hash, profile information, and timestamps for creation and update. The password is not stored in plain text; the system uses PBKDF2-HMAC-SHA256 with approximately 100,000 iterations.

The table is created when a user registers. It is read during login and profile retrieval. It is updated when the user changes profile information or resets a password. The user identifier is referenced by the sessions, audio_records, and user_settings tables. The exact column names and constraints are not documented, but the relationships are implied by the purpose of the table and by the authentication workflow.

The `users` table does not store the audio or the analysis results directly. Those are stored in separate tables so that a user can have many audio records and many analyses without duplicating identity data. This separation supports the history feature and keeps the identity record small.

### 8.2.2 sessions

The `sessions` table stores authenticated sessions. A session is created after a successful login and is used to authorize subsequent requests. The logical data includes a session identifier or token, a reference to the user, creation and expiry information, and a status or revocation indicator. The documented session duration is approximately twenty-four hours.

The table is read on each authenticated request to validate the session and to identify the user. It is updated or deleted when the user logs out or when the session expires. The session record allows the backend to reject requests that do not have a valid session and to avoid trusting a user identifier supplied by the client.

Separating sessions from users has several benefits. A user can have more than one active session, sessions can expire independently, and a compromised session can be invalidated without changing the user's password. The exact session token format and storage mechanism are not documented, so the report does not assert them.

### 8.2.3 audio_records

The `audio_records` table stores metadata about uploaded or recorded audio. The logical data includes an audio identifier, a reference to the owning user, the original file name or label, the storage path, the source (upload or recording), format information, duration, and timestamps. The actual audio file is stored in the `/uploads` directory; the table stores the reference and the descriptive metadata.

The table is created when the user submits audio. It is read when the system creates a job, when the report displays audio information, and when the history is listed. It is linked to the jobs table, so one audio record can be associated with one or more analysis jobs. The exact relationship cardinality is not documented, but the logical design allows an audio record to be analysed more than once, for example after a model update or a configuration change.

The table does not store the transcript or the analysis results. Those are stored in `analysis_results`, which is linked through the job. This separation keeps the audio metadata stable even if the analysis is repeated.

### 8.2.4 jobs

The `jobs` table stores the state of an analysis job. The logical data includes a job identifier, a reference to the audio record, a reference to the user, the job status, progress information, timestamps, and error information. The status values are not fully documented, but the workflow implies states such as queued, processing, completed, and failed. The frontend polls the job status to display progress.

The table is created when the user starts an analysis. It is updated as the pipeline progresses and when the pipeline completes or fails. It is read by the frontend through the job status API and by the backend when it assembles the report. The job record is the link between the audio input and the analysis result.

Separating jobs from analysis results allows the system to report progress before the result exists. It also allows the system to record a failure without losing the audio record. The exact status values and progress representation are not documented, so the report describes the lifecycle rather than asserting a specific state machine.

### 8.2.5 analysis_results

The `analysis_results` table stores the structured output of the pipeline. The logical data includes a result identifier, a reference to the job, the transcript, speaker segments, sound events, music analysis, acoustic features, separated source information, contextual understanding, and the risk assessment summary. The result may be stored as structured fields, JSON, or a combination of both; the project documentation does not specify the storage format.

The table is created when the pipeline completes. It is read when the user opens a report, browses history, or exports a result. It is the largest and most complex table because it holds the combined output of several models. The design allows the report to be reconstructed without re-running the pipeline.

The analysis result is linked to the job and, through the job, to the audio record and the user. It is also linked to the emergency event, which stores the risk assessment and notification status. The exact relationship between analysis_results and emergency_events is not documented, but the logical design suggests that one analysis can produce one or more emergency events, depending on how the assessment is recorded.

### 8.2.6 emergency_events

The `emergency_events` table stores the emergency assessment and the notification outcome. The logical data includes an event identifier, a reference to the analysis result or job, the risk score, the severity level, the risk factors, the supporting evidence, the reasoning, the recommended response, the emergency category, the notification mode, the notification status, and timestamps.

The table is created when the risk assessment produces an event that requires recording. It is read when the user views the emergency panel, when a reviewer inspects history, and when the notification service needs to know the category and status. It is updated when a notification is simulated or sent, and when a delivery result is received.

Separating emergency events from analysis results allows the system to track the response independently. A report can exist without a notification, and an emergency event can have a notification status that changes over time. The table also supports audit: a reviewer can see what was assessed, what was recommended, and what was sent.

### 8.2.7 user_settings

The `user_settings` table stores user preferences and notification configuration. The logical data includes a reference to the user, the notification mode (simulation or live), channel preferences, recipient information, and other application settings. The exact fields are not documented, so the report describes the categories rather than asserting specific column names.

The table is created or updated when the user changes settings. It is read when the notification service decides how to dispatch an alert. It is linked to the user, and it influences the behavior of the notification module. The table does not store the analysis results; it stores the configuration that determines how those results are delivered.

The settings table is important for safety. It allows the user to keep the system in simulation mode while testing, and to switch to live mode only when the credentials and recipients are configured. The project documentation does not describe a formal validation of the settings, so the report treats this as an operational responsibility.

## 8.3 Relationships

The seven tables form a logical relational model. Figure 8.1 presents the entity–relationship view.

FIGURE: 8.1 | images/figure_8_1.png | Logical entity–relationship diagram of the AudioMind database

Figure 8.1 presents the logical entity–relationship diagram of the AudioMind database. The `users` table is the identity anchor. It has a one-to-many relationship with `sessions`, a one-to-many relationship with `audio_records`, and a one-to-one relationship with `user_settings`. The `audio_records` table has a one-to-many relationship with `jobs`. The `jobs` table has a one-to-one relationship with `analysis_results`. The `analysis_results` table has a one-to-many relationship with `emergency_events`.

The diagram is logical rather than physical. It shows the relationships that follow from the documented purposes of the tables. It does not assert exact foreign-key names, cascade rules, or column definitions, because those details are not provided in the project documentation. The cardinalities are the most natural interpretation of the workflow: a user can have many sessions, audio records, and settings updates; an audio record can be analysed more than once; a job produces one result; a result can produce one or more emergency events.

TABLE: 8.2 | Logical relationships between the AudioMind tables

| Relationship | Cardinality | Meaning |
|---|---|---|
| users to sessions | One-to-many | A user can have multiple active or historical sessions |
| users to audio_records | One-to-many | A user can upload or record multiple audio files |
| users to user_settings | One-to-one | Each user has a settings record |
| audio_records to jobs | One-to-many | An audio record can be analysed in one or more jobs |
| jobs to analysis_results | One-to-one | A completed job produces one structured analysis result |
| analysis_results to emergency_events | One-to-many | An analysis can produce one or more emergency events or assessments |

The relationships support the main queries of the application. The history query joins users to audio_records and jobs to list a user's analyses. The report query joins jobs to analysis_results to retrieve the structured output. The emergency query joins analysis_results to emergency_events to retrieve the risk assessment and notification status. The settings query reads user_settings for the notification mode and channels.

The model also supports deletion and retention, although the exact deletion policy is not documented. If a user is deleted, the related sessions, audio records, and settings would need to be handled. If an audio record is deleted, the related jobs and results would need to be handled. The project documentation does not specify cascade behavior, so the report does not assert it. A production implementation would need a clear retention and deletion policy.

## 8.4 Schema Evolution and Data Integrity

The project documentation mentions inline schema migration checks for existing columns. This suggests that the implementation checks the database schema at startup or during access and adds missing columns when necessary. The approach is pragmatic for a project that evolves quickly and uses a file-based database. It avoids the overhead of a full migration framework.

Inline migration checks have benefits and risks. The benefit is that the application can start with an older database file and add the columns it needs without a separate migration step. The risk is that the checks may not cover every schema change, and they may not handle data transformations or rollbacks. A production system would benefit from a formal migration tool and a versioned schema.

The database design also relies on application-level integrity. The backend validates requests with Pydantic, checks session ownership, and stores references to audio and results. The exact foreign-key constraints are not documented. If foreign keys are not enforced by the database, the application must ensure that references remain valid. This is a limitation that should be addressed in a production version.

The use of SQLite has implications for concurrency. SQLite allows multiple readers but serializes writes. For a single-instance prototype with a small number of concurrent analyses, this is acceptable. For a larger deployment, a server database such as PostgreSQL would be more appropriate. The documented future enhancement to migrate to PostgreSQL reflects this limitation.

## 8.5 Data Retention and Security

AudioMind stores sensitive data: user credentials, session identifiers, audio recordings, transcripts, analysis results, and emergency events. The security of this data depends on several practices.

**Password protection.** Passwords are hashed with PBKDF2-HMAC-SHA256 and approximately 100,000 iterations. The plaintext password is not stored. The hash parameters are a documented implementation choice.

**Session protection.** Sessions expire after approximately twenty-four hours. The backend validates the session on authenticated requests. The exact token storage and transport mechanism are not documented, but the session table provides the basis for server-side validation.

**Access control.** The backend associates audio records, jobs, results, and settings with a user. The frontend should only display data belonging to the authenticated user. The project documentation does not describe a formal role-based access control model, so the report treats user-level access as the documented boundary.

**Secret management.** API keys and provider credentials are supplied through environment variables. They are not stored in the frontend. This is important because the frontend is delivered to the browser and cannot keep secrets.

**Retention.** The project documentation does not describe a retention or deletion policy for audio, transcripts, or analysis results. This is a gap. A production system should define how long data is kept, how users can delete their data, and how backups are protected.

**Database file protection.** The SQLite database is a file on the server. Its protection depends on the hosting environment, file permissions, and backups. The project documentation does not describe these controls in detail. The report therefore treats them as deployment responsibilities.

The database design is appropriate for the project's scope, but it is not a complete security architecture. Chapter 12 evaluates the security posture, and Chapter 13 lists the future enhancements that would strengthen it.

[[PAGEBREAK]]

# CHAPTER 9 – MODULE DESCRIPTION

## 9.1 Module Overview

AudioMind is organized into twelve functional modules. Each module has a defined purpose, a set of technologies, an input, a processing step, and an output. The modules are not completely independent; they are connected by the pipeline and by the shared analysis result. The purpose of this chapter is to describe each module in enough detail to explain how it contributes to the complete system.

TABLE: 9.1 | The twelve AudioMind modules and their primary responsibilities

| Module | Primary responsibility | Main output |
|---|---|---|
| Authentication | Registration, login, sessions, profile, password reset, OTP, settings | Authenticated session and user context |
| Audio Input | File upload and microphone recording | Stored audio record |
| Audio Preprocessing | Decoding, normalization, acoustic feature extraction | Normalized WAV and acoustic features |
| Speech Recognition | Whisper transcription and filtering | Transcript and speech segments |
| Speaker Analysis | MFCC clustering and speaker segmentation | Speaker count and speaker segments |
| Sound Event Detection | AST classification over AudioSet | Labeled sound events with time ranges |
| Music Analysis | HPSS, BPM, chroma, key, and genre heuristics | Music characteristics and interpretation |
| Source Separation | HT-Demucs separation | Vocals, drums, bass, and other stems |
| Gemini Context Analysis | Scene description and contextual interpretation | Context summary and emergency interpretation |
| Emergency Risk Assessment | Multi-signal scoring and explanation | Risk score, severity, factors, evidence, reasoning, response |
| Notification | Email, SMS, and voice dispatch | Notification status and event log |
| Report and History | Report assembly, history, and export | Structured report and stored history |

The twelve modules can be grouped into four layers. Authentication, Audio Input, and Report and History form the application layer. Preprocessing, Speech Recognition, Speaker Analysis, Sound Event Detection, Music Analysis, and Source Separation form the analysis layer. Gemini Context Analysis and Emergency Risk Assessment form the interpretation and decision layer. Notification forms the response layer. This grouping is consistent with the architecture in Chapter 7.

## 9.2 Authentication Module

**Purpose.** The Authentication module controls access to the application. It ensures that only registered and authenticated users can upload audio, run analyses, view reports, and change settings. It also provides the user context that links audio records, jobs, results, and settings to the correct person.

**Technologies.** The module uses FastAPI for the authentication routes, Pydantic for request and response validation, aiosqlite for database access, and PBKDF2-HMAC-SHA256 with approximately 100,000 iterations for password hashing. The frontend uses React to render the registration, login, profile, password reset, OTP, and settings screens. Sessions last approximately twenty-four hours.

**Input.** The module receives registration details, login credentials, session tokens, profile updates, password reset requests, OTP codes, and settings changes. The input arrives as JSON requests from the frontend.

**Processing.** On registration, the module validates the input, checks for an existing account, hashes the password, and stores the user record. On login, it retrieves the user, verifies the password hash, creates a session, and returns the session token. On authenticated requests, it validates the session, checks the expiry, and identifies the user. On logout, it invalidates the session. On password reset and OTP verification, it follows the documented reset and verification flow. On settings changes, it validates and stores the new preferences.

**Output.** The module produces an authenticated session, a user context for subsequent requests, and updated profile or settings records. It returns errors for invalid credentials, expired sessions, duplicate accounts, or invalid input.

The Authentication module is a prerequisite for the other modules. Without a valid session, the backend should reject audio uploads, job creation, report access, history queries, export, and notification actions. The module therefore protects both the data and the workflow.

## 9.3 Audio Input Module

**Purpose.** The Audio Input module receives audio from the user. It supports two input paths: file upload and microphone recording. The module validates the input, stores the audio, creates an audio record, and prepares the data for preprocessing.

**Technologies.** The module uses React for the upload and recording interface, the browser's microphone API for recording, FastAPI for the upload endpoint, and the server file system for storage. The uploaded or recorded audio is stored under `/uploads`. The module uses the documented API categories for audio intelligence and job creation.

**Input.** The module receives an audio file or a recorded audio blob, together with the authenticated session and optional metadata such as a title or description. The input may be in a format such as WAV, MP3, or another supported audio format.

**Processing.** The module validates the session and the request, checks the audio input, stores the file, and creates an audio record in the database. It then creates an analysis job and associates the job with the audio record and the user. If the input is a recording, the module handles the browser recording format and stores it in the same way as an uploaded file.

**Output.** The module produces a stored audio file, an audio record, and a job identifier. The frontend uses the job identifier to poll the analysis status. The audio record provides the metadata that the report displays.

The module does not perform the analysis itself. It prepares the input and hands it to the pipeline. This separation allows the input path to change without changing the analysis modules.

## 9.4 Audio Preprocessing Module

**Purpose.** The Audio Preprocessing module converts heterogeneous input into a consistent representation for analysis. It decodes the audio, normalizes it to WAV, and extracts acoustic features that describe the recording.

**Technologies.** The module uses a fallback chain of FFmpeg, soundfile, librosa, and pydub for decoding. It uses librosa and NumPy for acoustic feature extraction. The normalized WAV is the common input for the later analysis stages.

**Input.** The module receives the stored audio file and its metadata from the Audio Input module.

**Processing.** The module attempts to decode the audio with FFmpeg. If that fails, it tries soundfile, then librosa, then pydub. The fallback chain is designed to handle different codecs and container formats. Once the audio is decoded, the module normalizes it to WAV and extracts acoustic features: BPM, harmonic ratio, spectral centroid, frequency bands, and energy characteristics. The module may also prepare the audio for the model-specific sample rates and channel layouts.

**Output.** The module produces a normalized WAV file and an acoustic feature set. The WAV file is used by speech recognition, speaker analysis, sound event classification, music analysis, and source separation. The acoustic features are included in the report and used by the risk assessment.

The preprocessing module is a single point of failure for the pipeline. If the audio cannot be decoded, the later stages cannot run. The fallback chain reduces this risk, but it does not eliminate it. The job record should capture a decoding failure so that the user can see what happened.

## 9.5 Speech Recognition Module

**Purpose.** The Speech Recognition module converts speech into text. It produces a transcript with segment timestamps and applies filtering to remove common hallucination and repetition patterns.

**Technologies.** The module uses OpenAI Whisper with the `whisper-base` model. It also supports an AssemblyAI fallback in the implementation. The filtering layer is implemented in the backend service logic.

**Input.** The module receives the normalized WAV from the preprocessing stage.

**Processing.** The module runs Whisper on the audio, producing a transcript and segment timestamps. It then applies hallucination filtering, repetition detection, and removal of common meaningless transcription patterns. The filtering is important because Whisper can produce repeated phrases or invented text in silence, music, or noise. If the primary path is unavailable, the module can use the AssemblyAI fallback.

**Output.** The module produces a cleaned transcript and speech segments. The transcript is displayed in the report, used by the Gemini contextual stage, and searched for distress-related keywords in the risk assessment.

The module does not claim perfect transcription. The report should present the transcript as a model output that the user can review against the audio. The separated vocals can help the user verify difficult segments.

## 9.6 Speaker Analysis Module

**Purpose.** The Speaker Analysis module estimates how many people are speaking and identifies speaker segments. It allows the report to show who spoke when, without requiring the user to specify the number of speakers.

**Technologies.** The module uses MFCC features, agglomerative clustering, and silhouette analysis. The MFCC extraction and signal processing are supported by librosa and NumPy; the clustering and silhouette analysis are supported by scikit-learn.

**Input.** The module receives the normalized WAV from the preprocessing stage.

**Processing.** The module extracts MFCC features from short frames of the audio. It computes a similarity or distance structure between frames or segments and applies agglomerative clustering. It uses silhouette analysis to evaluate different cluster counts and to estimate the number of speakers. The result is a set of speaker segments with start and end times.

**Output.** The module produces a speaker count and speaker segments. The segments are displayed in the report and the timeline, and they are included in the contextual prompt for Gemini.

Speaker analysis is inherently uncertain when speakers overlap, when the recording is noisy, or when the speakers have similar voices. The silhouette-based estimate is a heuristic, not a guarantee. The report should present the estimated count and allow the user to inspect the segments.

## 9.7 Sound Event Detection Module

**Purpose.** The Sound Event Detection module identifies environmental and emergency-related sounds. It provides the labels that support the report's description of the scene and the risk assessment's emergency signal.

**Technologies.** The module uses the Audio Spectrogram Transformer model `ast-finetuned-audioset-10-10-0.4593`. The model is trained on AudioSet, which contains 527 sound event categories. The module uses full-audio analysis and sliding-window analysis with a window of approximately two seconds and a hop of approximately one second.

**Input.** The module receives the normalized WAV from the preprocessing stage.

**Processing.** The module computes spectrogram features and runs the AST model. For full-audio analysis, it produces a set of labels for the recording. For sliding-window analysis, it moves a window across the audio and produces labels for each window, which provides temporal localization. The labels are grouped into emergency, human, music, nature, and vehicle categories.

**Output.** The module produces labeled sound events with time ranges and scores. The events are displayed in the report and the timeline. Emergency-related labels are passed to the risk assessment as one of the signals.

The module does not decide whether an event is an emergency. It provides evidence. A scream label in a film, a song, or a real distress situation looks similar to the model. The contextual and risk stages are responsible for interpreting the label in combination with other evidence.

## 9.8 Music Analysis Module

**Purpose.** The Music Analysis module describes the musical content and acoustic environment of the recording. It supports the report's interpretation and provides a mitigating factor for the risk assessment.

**Technologies.** The module uses librosa for harmonic–percussive source separation, tempo and BPM estimation, chroma analysis, key estimation, and genre heuristics. It uses NumPy for numerical operations and the acoustic features from preprocessing.

**Input.** The module receives the normalized WAV from the preprocessing stage.

**Processing.** The module applies HPSS to separate harmonic and percussive components. It estimates tempo and BPM from the percussive component or the onset envelope. It computes chroma features and estimates the key. It applies genre heuristics based on tempo, rhythm, and spectral characteristics. The results are combined into a music analysis object.

**Output.** The module produces music characteristics such as BPM, key, chroma summary, genre heuristic, and a description of the musical content. The music analysis is displayed in the report and included in the contextual prompt. In the risk assessment, a strong music presence can act as a mitigating factor, because it may explain high energy or sustained harmonic content.

Music analysis is not a source of truth about whether a sound is an emergency. It is a contextual signal. A recording can contain music and an emergency at the same time. The mitigation logic should reduce the weight of music-like energy, not suppress the other signals.

## 9.9 Source Separation Module

**Purpose.** The Source Separation module separates a mixed recording into individual components. It allows the user to listen to vocals, drums, bass, or other components and supports the interpretation of dense audio.

**Technologies.** The module uses Facebook Demucs with the HT-Demucs model. It supports two-stem and four-stem separation. The separated stems are stored under `/separated` and served as static resources.

**Input.** The module receives the normalized WAV from the preprocessing stage.

**Processing.** The module loads the HT-Demucs model, prepares the audio, and runs the separation. The four-stem mode produces vocals, drums, bass, and other. The two-stem mode produces a simpler separation. The module writes the stems to the `/separated` directory and records their references.

**Output.** The module produces separated audio stems and metadata. The frontend can access the stems through the documented static resource path. The report can indicate that separation was performed and list the available stems.

Source separation is computationally expensive. The job-based workflow allows it to run without blocking the user interface. The exact separation quality depends on the model and the input. The report does not claim a specific quality metric.

## 9.10 Gemini Context Analysis Module

**Purpose.** The Gemini Context Analysis module converts the outputs of the analysis stages into a contextual interpretation. It describes the scene, interprets the sounds, provides an emergency assessment, and generates a summary.

**Technologies.** The module uses Google Gemini 2.0 Flash through the Gemini API. It receives structured inputs from the backend and returns a structured or textual response that is parsed and stored.

**Input.** The module receives the transcript, speaker information, sound events, music analysis, acoustic features, and source separation information from the earlier stages. It may also receive audio metadata such as duration and source.

**Processing.** The module constructs a prompt that combines the stage outputs. It asks Gemini to describe the scene, interpret the sounds, assess whether the combination suggests an emergency, and produce a summary. The response is parsed and stored in the analysis result. The Gemini emergency assessment becomes one of the signals in the risk assessment.

**Output.** The module produces a scene description, a sound interpretation, an emergency assessment, and a summary. These outputs are displayed in the report and used by the risk assessment.

The module is a contextual interpreter, not the sole decision-maker. Its output can be affected by the quality of the transcript, the completeness of the sound events, and the prompt. The report should present the interpretation as a model-generated explanation that the user can review.

## 9.11 Emergency Risk Assessment Module

**Purpose.** The Emergency Risk Assessment module combines multiple signals into an explainable assessment of emergency risk. It produces a score, a severity level, risk factors, supporting evidence, reasoning, and a recommended response.

**Technologies.** The module is implemented in the backend service logic. It uses the outputs of the AST classifier, the transcript filtering and keyword analysis, the acoustic analysis, the Gemini assessment, and the music analysis. It may use rule-based logic, weighted scoring, or a combination of both; the project documentation does not specify the exact algorithm.

**Input.** The module receives emergency-related AST labels, distress-related transcript keywords, acoustic energy, the Gemini emergency assessment, and music-related mitigation factors. It also receives the user settings that determine whether a notification is required.

**Processing.** The module normalizes the signals, extracts evidence, and combines them into a risk score from 0 to 100. It maps the score to a severity level: PEACEFUL (0–20), INFO (21–40), WARNING (41–70), or CRITICAL (71–100). It records the factors that contributed to the score, the evidence that supports them, the reasoning that explains the combination, and a recommended response. The exact weights and thresholds are not documented, so the report describes the structure and the signals rather than asserting numerical weights.

**Output.** The module produces a risk score, severity, risk factors, supporting evidence, reasoning, and a recommended response. The assessment is stored in the analysis result and, when appropriate, in an emergency event. It is displayed in the report's emergency panel and used by the notification module.

The module is the explainability centre of the system. A score without factors and evidence would not satisfy the project's goals. The module therefore records not only the result but also the basis for the result. This makes the assessment reviewable and supports trust.

## 9.12 Notification Module

**Purpose.** The Notification module delivers emergency notifications through email, SMS, and voice calls. It supports simulation and live modes and records the outcome of each action.

**Technologies.** The module uses SMTP/Gmail for email, Twilio SMS for text messages, and Twilio Voice for voice calls. It uses the user settings to determine the mode, channels, and recipients. It records the notification status in the emergency event.

**Input.** The module receives the risk assessment, the emergency category, the user settings, and the recipient information. It may also receive the report summary or a link to the report.

**Processing.** The module checks the notification mode. In simulation mode, it logs the action without contacting providers. In live mode, it selects the channel and sends the message through the configured provider. It handles the provider response and records the delivery status. If a provider fails, it records the failure so that the user can see what happened.

**Output.** The module produces a notification status and an event log. The status is displayed in the emergency panel and stored in the database.

The module does not replace emergency services. It sends messages to configured recipients through commercial providers. The system should make this boundary clear to the user and should default to simulation mode during testing.

## 9.13 Report and History Module

**Purpose.** The Report and History module assembles the analysis outputs into a structured report and stores the result for later review. It also supports export and the history view.

**Technologies.** The module uses FastAPI for report and history routes, Pydantic for response models, aiosqlite for database access, SQLite for persistence, and React for the report and history interface. The report may include the waveform and the multi-track timeline.

**Input.** The module receives the analysis result, the emergency event, the audio metadata, and the user context. It also receives history queries and export requests.

**Processing.** The module retrieves the analysis result and its related audio record, job, and emergency event. It assembles the report sections: audio information, transcript, speaker segments, sound events, music analysis, acoustic features, separated sources, contextual understanding, risk score, severity, factors, evidence, reasoning, and recommended response. It stores the report for history and formats it for export.

**Output.** The module produces a structured report, a history list, and an export file. The report is displayed in the frontend, and the history allows the user to reopen previous analyses.

The module is the user's primary interface to the analysis. It must present complex information in a readable order. The documented frontend includes a waveform, a multi-track timeline, a report, an emergency panel, history, and export, which suggests a layered presentation rather than a single dense page.

## 9.14 Module Interaction Summary

The modules interact through a shared result object and a job lifecycle. Table 9.2 summarizes the main interfaces.

TABLE: 9.2 | Module interfaces and data hand-offs

| From | To | Data exchanged |
|---|---|---|
| Authentication | All protected modules | Authenticated user context and session |
| Audio Input | Audio Preprocessing | Stored audio file and metadata |
| Audio Preprocessing | Speech Recognition, Speaker Analysis, Sound Event Detection, Music Analysis, Source Separation | Normalized WAV and acoustic features |
| Speech Recognition | Gemini Context Analysis, Emergency Risk Assessment | Transcript, speech segments, and distress keywords |
| Speaker Analysis | Gemini Context Analysis, Report | Speaker count and segments |
| Sound Event Detection | Gemini Context Analysis, Emergency Risk Assessment, Report | Labeled events and emergency-related labels |
| Music Analysis | Gemini Context Analysis, Emergency Risk Assessment, Report | Music characteristics and mitigation context |
| Source Separation | Report | Separated stems and metadata |
| Gemini Context Analysis | Emergency Risk Assessment, Report | Scene description, interpretation, and emergency assessment |
| Emergency Risk Assessment | Notification, Report, History | Score, severity, factors, evidence, reasoning, and response |
| Notification | Emergency Event, Report | Notification status and delivery result |
| Report and History | Frontend | Structured report, history list, and export |

The interfaces show that the pipeline is not a simple chain. Several stages run independently on the normalized audio and then converge at the contextual stage. The risk assessment is the convergence point for the safety signals. The report is the convergence point for the user-facing outputs.

The module structure also shows where failures can propagate. A decoding failure stops the pipeline. A speech recognition failure affects the transcript and the contextual stage. A sound event failure removes one of the risk signals. A Gemini failure removes the contextual interpretation. A notification failure does not prevent the report from being produced, but it affects the response. The job record and the report should distinguish between a complete analysis and a partial analysis.

In summary, the twelve modules provide a complete view of AudioMind from access control to notification. The next chapter explains how these modules are implemented and how they work together in the end-to-end workflow.

[[PAGEBREAK]]

# CHAPTER 10 – IMPLEMENTATION AND WORKING PRINCIPLE

## 10.1 Implementation Overview

AudioMind is implemented as a full-stack application with a React frontend, a FastAPI backend, a SQLite database, and a set of AI and audio services. The backend main file is approximately 981 lines and contains approximately thirty-one route handlers. The backend also contains approximately ten specialized service modules. The frontend contains approximately twelve React components and a CSS design system of approximately 1,574 lines.

The implementation follows the architecture described in Chapter 7. The frontend handles authentication, audio input, progress, reports, history, export, and settings. The backend handles request validation, session management, job creation, pipeline orchestration, persistence, and notification dispatch. The intelligence layer runs Whisper, AST, Demucs, Gemini, librosa, and scikit-learn. The data layer stores users, sessions, audio records, jobs, results, events, and settings in SQLite and stores audio files in `/uploads` and separated stems in `/separated`.

This chapter explains how the implementation works. It focuses on the control flow and the integration points rather than on line-by-line code. Appendix II provides interface-level documentation and clearly labelled representative patterns for the core functions, because the original source tree was not available in the workspace.

## 10.2 Frontend Implementation

The frontend is a single-page React application built with Vite 8. It uses React 19 components, lucide-react icons, and a custom Vanilla CSS design system. The interface is organized around the user's workflow rather than around the backend's module structure.

**Authentication screens.** The frontend provides registration and login forms, profile access, password reset, OTP verification, and settings. The forms validate input, send requests to the backend, and store the session state needed for subsequent requests. The interface distinguishes between an unauthenticated state and an authenticated state, and it prevents access to analysis screens without a session.

**Audio input.** The upload screen allows the user to select an audio file and submit it for analysis. The recording screen uses the browser microphone API to capture audio, provides recording controls, and submits the recording in the same way as an uploaded file. The interface shows the selected file or recording and allows the user to start the analysis.

**Progress and status.** After the user submits audio, the frontend receives a job identifier and displays a processing view. It polls the backend for job status and progress. The processing view shows the current stage or a general progress indicator, and it handles the completed and failed states. The documented implementation uses polling rather than WebSockets.

**Waveform and timeline.** The report view includes an audio waveform and a multi-track timeline. The waveform helps the user see the energy envelope of the recording. The timeline aligns the transcript, speaker segments, sound events, and music information so that the user can inspect what happened at a given time. This is one of the most important interface features because it turns separate model outputs into a coherent temporal view.

**Report.** The report view presents the analysis in sections: audio information, transcript, speaker segments, sound events, music analysis, acoustic features, separated sources, contextual understanding, emergency risk, severity, factors, evidence, reasoning, and recommended response. The report is designed to be read from a summary to the details, so that a user can understand the result quickly and then inspect the evidence.

**Emergency panel.** The emergency panel highlights the risk score, severity, category, risk factors, supporting evidence, reasoning, and recommended response. It provides the notification controls and shows the notification status. The panel is the main interface for the safety workflow.

**History and export.** The history view lists previous analyses and allows the user to reopen a report. The export action allows the user to download the result. The exact export formats are not fully documented, and the testing chapter notes that complete CSV export tests are not available.

**Settings.** The settings view allows the user to configure application and notification preferences, including the notification mode and channels. The settings are stored in the database and used by the notification service.

TABLE: 10.1 | Frontend functional areas and implementation notes

| Functional area | Implementation note |
|---|---|
| Registration and login | React forms with validation and backend authentication |
| Profile and settings | Authenticated views backed by user and settings records |
| Audio upload | File selection and submission to the audio API |
| Microphone recording | Browser recording controls and submission |
| Processing view | Job status polling and progress display |
| Waveform | Audio energy visualization |
| Multi-track timeline | Temporal alignment of transcript, speakers, events, and music |
| Report | Structured sections for analysis outputs |
| Emergency panel | Risk score, severity, factors, evidence, reasoning, response, and notification status |
| History | List and reopen previous analyses |
| Export | Download of analysis results |
| Styling and icons | Vanilla CSS design system and lucide-react icons |

The frontend has several documented limitations. The separated stem playback uses a hardcoded localhost URL, which is a deployment issue. The password toggle is missing a CSS class. Some exported API functions are unused. There is no request cancellation with AbortController, and blob URLs are not consistently revoked. There is no dedicated React error boundary. These issues are discussed in Chapter 12.

## 10.3 Backend Implementation

The backend is a FastAPI application served by Uvicorn. It is organized around route handlers and service modules. The main file contains approximately thirty-one route handlers, and the service modules contain the specialized analysis logic.

**Application startup.** The backend loads environment variables through python-dotenv, initializes the database connection, and prepares the service modules. The database schema is initialized or checked at startup, including the inline migration checks for existing columns. The application then exposes the API routes and the static resource paths.

**Request handling.** FastAPI receives the request, validates the payload with Pydantic, and routes it to the appropriate handler. Protected routes validate the session and identify the user. The handler calls the relevant service, performs the database operation, and returns a JSON response. Errors are returned with an appropriate status code and message.

**Job creation.** When the user submits audio, the backend stores the file, creates an audio record, creates a job, and starts the pipeline. The pipeline may run through FastAPI BackgroundTasks or a similar asynchronous mechanism. The handler returns the job identifier so that the frontend can poll for status.

**Pipeline orchestration.** The orchestrator calls the preprocessing, speech recognition, speaker analysis, sound event classification, music analysis, source separation, Gemini contextual understanding, risk assessment, and notification services. It passes the outputs from one stage to the next and assembles the final result. If a stage fails, the orchestrator records the failure in the job and returns an error state.

**Persistence.** The backend stores the audio record, job state, analysis result, emergency event, and notification status in SQLite through aiosqlite. It reads the data back for reports, history, and export. The database operations are asynchronous so that they do not block the event loop.

**Static resources.** The backend serves uploaded audio from `/uploads` and separated stems from `/separated`. These paths are documented static resources. The frontend uses them to play the original audio and the separated stems.

TABLE: 10.2 | API categories and backend responsibilities

| API category | Backend responsibility |
|---|---|
| Authentication | Validate registration and login, hash passwords, create and validate sessions |
| Profile | Read and update user profile information |
| User settings | Read and update notification mode, channels, and preferences |
| Audio intelligence | Accept audio, store it, create records, expose metadata and stems |
| Analysis jobs | Create jobs, update status and progress, return results |
| History | List previous analyses and retrieve reports |
| Export | Generate a downloadable result |
| Emergency alerts | Retrieve emergency events, severity, evidence, and notification status |
| Notifications | Simulate or send email, SMS, and voice notifications |

The backend is intentionally monolithic in its main file. The benefit is that the application is easy to start and the route handlers are close to the orchestration logic. The cost is that the file is large and mixes concerns. The documented future enhancement is to refactor the backend into separate router packages.

## 10.4 Database Implementation

The database is implemented with SQLite and aiosqlite. The database file is `audio_intelligence.db`. The backend initializes the seven tables and performs inline schema migration checks for existing columns. The database operations are asynchronous and are executed through aiosqlite connections.

The implementation uses the database for five main purposes. First, it stores user identity and credentials. Second, it stores sessions and expiry. Third, it stores audio metadata and job state. Fourth, it stores analysis results and emergency events. Fifth, it stores user settings.

The database layer is kept separate from the model layer. The models do not write directly to the database; the backend services collect their outputs and persist them. This separation makes it easier to change the schema or the models without rewriting the analysis code.

The database implementation has several limitations. SQLite is a file-based database with limited write concurrency. The inline migration checks are pragmatic but not a full migration framework. The exact foreign-key constraints are not documented. A production implementation would benefit from a server database, a versioned schema, and explicit retention policies.

## 10.5 AI Model Integration

The AI model integration is the most technically demanding part of the implementation. Each model has its own input format, output format, dependencies, and failure modes. The backend services wrap the models and present a consistent interface to the orchestrator.

**Whisper integration.** The speech recognition service loads the `whisper-base` model and runs it on the normalized WAV. It receives the transcript and segment timestamps, applies the hallucination and repetition filters, and returns the cleaned transcript. If the primary path is unavailable, the service can use the AssemblyAI fallback.

**AST integration.** The sound event service loads the AST model and its feature extractor. It prepares the audio, runs the full-audio analysis, and runs the sliding-window analysis with approximately two-second windows and one-second hops. It maps the model outputs to the AudioSet labels and groups them into emergency, human, music, nature, and vehicle categories.

**Demucs integration.** The source separation service loads HT-Demucs and runs the separation. It writes the stems to `/separated` and returns their references. The service supports two-stem and four-stem modes.

**Gemini integration.** The contextual service constructs a prompt from the transcript, speaker segments, sound events, music analysis, acoustic features, and source separation information. It calls Gemini 2.0 Flash and parses the response into a scene description, sound interpretation, emergency assessment, and summary. The service records the model's output in the analysis result.

**librosa and scikit-learn integration.** The music analysis service uses librosa for HPSS, BPM, chroma, key, and genre heuristics. The speaker analysis service uses MFCC features and scikit-learn for agglomerative clustering and silhouette analysis. These libraries provide the signal processing and clustering foundation that complements the deep learning models.

**Failure handling.** The integration must handle model loading errors, invalid audio, timeouts, and provider errors. The documented implementation includes decoding fallbacks and an AssemblyAI fallback. The job record should capture failures so that the user can see which stage failed. The project documentation does not describe a complete retry policy for every model, so the report treats this as a limitation.

## 10.6 End-to-End Working Principle

The end-to-end workflow is shown in Figure 10.1.

FIGURE: 10.1 | images/figure_10_1.png | End-to-end implementation workflow of AudioMind

Figure 10.1 presents the end-to-end implementation workflow. The workflow has six phases: authenticate, input, create job, analyse, assess, and report and notify. The top band represents the user request, which moves through the phases in order. The bottom band represents the SQLite history and audit trail, which stores the records produced by the phases.

In the authentication phase, the user logs in or registers. The React UI sends the credentials to FastAPI. FastAPI validates them against the users and sessions tables and returns a session. In the input phase, the user uploads or records audio. The UI sends the audio to the backend, which stores it in `/uploads` and creates an audio record. In the job phase, the backend creates a job and returns the job identifier. The UI displays a progress view.

In the analyse phase, the orchestrator runs the nine-stage pipeline. Preprocessing produces the normalized WAV and acoustic features. Whisper produces the transcript. Speaker analysis produces the speaker segments. AST produces the sound events. Music analysis produces the music characteristics. Demucs produces the separated stems. The results are stored in `analysis_results`. In the assess phase, Gemini produces the contextual interpretation, and the risk assessment combines the signals into a score, severity, factors, evidence, reasoning, and recommended response. The emergency event is stored in `emergency_events`.

In the report and notify phase, the backend assembles the report and returns it to the UI. If the assessment requires a notification, the notification service sends email, SMS, or voice messages through the configured providers. The notification status is recorded. The UI displays the report, the emergency panel, and the history. The user can review the result, export it, or open a previous analysis.

The workflow is asynchronous. The upload request returns a job identifier rather than waiting for the complete analysis. The UI polls the job status and displays progress. This design is appropriate for long-running model inference, but it introduces the documented polling overhead. A future enhancement is to use WebSockets for real-time progress.

## 10.7 Notification Service Implementation

The notification service is responsible for the response layer. It receives the risk assessment and the user settings, determines the mode and channel, and dispatches the message.

**Email.** The email path uses SMTP with Gmail as a documented provider. The service connects to the SMTP server, authenticates with the configured credentials, constructs the message, and sends it to the recipient. The message can include the emergency category, the risk severity, and a summary of the analysis.

**SMS.** The SMS path uses Twilio. The service creates a message through the Twilio API, specifying the sender, recipient, and body. The message is concise and identifies the emergency category and the report.

**Voice.** The voice path uses Twilio Voice. The service initiates a call and delivers a message. The exact call flow is not fully documented, but the channel is part of the documented notification workflow.

**Simulation and live modes.** In simulation mode, the service logs the action without contacting providers. This is the safe path for testing. In live mode, the service uses the configured credentials and recipients. The mode is stored in the user settings and checked before dispatch.

**Status recording.** The service records the notification status in the emergency event. If the provider returns an error, the service records the failure. The user can see the status in the emergency panel and in history.

The notification service has several limitations. Delivery depends on external providers and correct configuration. The system does not guarantee delivery. It does not automatically contact public emergency services. The report describes the service as a configured notification path, not as a certified emergency response.

## 10.8 Security Implementation

The security implementation covers authentication, sessions, password storage, secret management, and access control.

**Password storage.** Passwords are hashed with PBKDF2-HMAC-SHA256 and approximately 100,000 iterations. The plaintext password is not stored. The hash is verified during login.

**Sessions.** A session is created after login and expires after approximately twenty-four hours. The backend validates the session on protected requests. The session table provides the basis for server-side validation.

**Secret management.** API keys and provider credentials are supplied through environment variables. They are not embedded in the frontend. The backend uses them to call Gemini, SMTP, and Twilio.

**Access control.** Audio records, jobs, results, and settings are associated with a user. The backend should ensure that a user can only access their own data. The project documentation does not describe a formal role-based access control model, so user-level access is the documented boundary.

**Input validation.** Pydantic validates request data at the API boundary. The backend should also validate file types, sizes, and session ownership. The exact validation rules are not fully documented.

**Transport.** The deployed backend uses HTTPS through Render.com. The development environment may use HTTP on localhost. The report does not claim additional transport security beyond the deployment platform.

The security implementation is appropriate for a prototype, but it is not a complete security architecture. The project does not document rate limiting, multi-factor authentication, a formal secrets manager, or a complete retention policy. These gaps are recorded in Chapter 12.

## 10.9 Error Handling and Recovery

AudioMind has several error-handling mechanisms.

**Decoding fallback.** If FFmpeg cannot decode the audio, the preprocessing module tries soundfile, librosa, and pydub. This increases the chance that a supported file can still be processed.

**Speech recognition fallback.** If the primary Whisper path is unavailable, the implementation supports an AssemblyAI fallback. This provides an alternative transcription path.

**Job status.** The job record captures the status and error information. The frontend can display a failed state rather than waiting indefinitely.

**Stage-level failure.** If a stage fails, the orchestrator should record which stage failed and whether the analysis can continue. The project documentation does not describe a complete partial-result policy, so the report does not claim that every failure produces a partial report.

**Notification failure.** If a notification provider fails, the service records the failure in the emergency event. The report can still be produced even if the notification fails.

**User feedback.** The frontend should show clear error messages and allow the user to retry or investigate. The documented implementation includes progress and error states, but the report does not claim exhaustive error handling for every endpoint.

The error-handling design is pragmatic. It addresses the most common failure modes, but it does not provide a complete recovery strategy for every model or provider. This is a documented limitation and a future enhancement.

## 10.10 Implementation Challenges

The project documentation identifies several challenges and solutions. They are summarized in Table 10.3.

TABLE: 10.3 | Implementation challenges and documented solutions

| Challenge | Documented solution |
|---|---|
| Audio format compatibility | Multiple fallback decoding libraries: FFmpeg, soundfile, librosa, and pydub |
| Speech hallucinations | Custom transcript filtering, repetition detection, and removal of meaningless patterns |
| Unknown speaker count | MFCC-based clustering and silhouette analysis |
| Emergency detection complexity | Multi-signal emergency scoring with evidence and reasoning |
| Long-running processing | Job tracking and progress polling |
| Database schema evolution | Inline schema migration checks for existing columns |

Each challenge reflects a real tension in the implementation. Audio format compatibility is a preprocessing problem that cannot be solved by a single decoder. Speech hallucinations are a model behaviour that requires a filtering layer. Unknown speaker count is a clustering problem that requires an estimate rather than a fixed input. Emergency detection is an interpretation problem that requires multiple signals. Long-running processing is an orchestration problem that requires a job model. Schema evolution is a persistence problem that requires migration checks.

The solutions are not perfect. The decoding fallback can still fail for unusual formats. The transcript filter cannot remove every hallucination. The speaker estimate can be wrong when speakers overlap. The risk assessment can produce false positives or false negatives. The job model can still leave a job in a processing state if the backend crashes. The migration checks can miss a schema change. The report acknowledges these limits rather than presenting the solutions as complete.

## 10.11 Implementation Summary

The implementation of AudioMind demonstrates how a set of complementary models can be integrated into a complete web application. The frontend provides the workflow and the visualization. The backend provides authentication, job management, orchestration, persistence, and notifications. The AI layer provides speech, speaker, sound event, music, source separation, and contextual analysis. The database provides history and audit.

The implementation is not a production-grade emergency response system. It is a prototype that shows how audio intelligence and safety monitoring can be combined in a single explainable workflow. Its strengths are the breadth of the analysis, the explainability of the risk assessment, the multi-channel notification path, and the complete user interface. Its limitations are the lack of quantitative performance validation, the monolithic backend, the SQLite and BackgroundTasks scaling constraints, and the documented frontend and security gaps. These strengths and limitations are evaluated in Chapter 12.

[[PAGEBREAK]]

# CHAPTER 11 – TESTING

## 11.1 Testing Approach

The AudioMind test set is a collection of standalone Python test scripts rather than a pytest suite. The documented files are `test_auth.py`, `test_e2e.py`, `test_pipeline.py`, `test_smtp.py`, and `check_smtp.py`. The scripts cover authentication, the end-to-end workflow, pipeline integration, and SMTP simulation. The project documentation states that the end-to-end test contains sixteen steps or assertions and that these assertions pass. It also states that SMTP delivery has been verified in simulation mode.

The testing approach is functional and workflow-oriented. It checks that the application can authenticate a user, accept audio, create a job, run the pipeline, produce a result, and exercise the notification path. It does not attempt to benchmark model accuracy, measure latency, or compare AudioMind with other systems. The report therefore distinguishes between verified functional behaviour and unverified performance claims.

The test scripts are not integrated with a continuous integration pipeline. They are run manually or from the development environment. The project documentation does not describe a test runner configuration, fixtures, mocking strategy, or coverage report. These gaps are important because they limit reproducibility and make it difficult to detect regressions automatically.

The chapter uses four status labels:

- **Documented as passing:** the project documentation explicitly states that the test or suite passed.
- **Test file exists; individual assertions not enumerated:** the test file is documented, but the report does not have a per-assertion result list.
- **Verified in simulation:** the workflow was exercised in simulation mode without sending live messages.
- **Proposed or not documented:** the test is recommended or implied, but no completed result is documented.

This labelling is deliberate. The report does not upgrade an unverified area to “passed” merely because the feature exists.

## 11.2 Test Environment

The test environment is the development environment described in the project documentation. The backend runs with Uvicorn on port 8000, the frontend runs with Vite on port 5173, and the database is the SQLite file `audio_intelligence.db`. The tests use the application's API and the simulation path for notifications.

TABLE: 11.1 | Documented test environment

| Component | Configuration |
|---|---|
| Backend | FastAPI application served by Uvicorn on port 8000 |
| Frontend | React and Vite development server on port 5173 |
| Database | SQLite file `audio_intelligence.db` |
| Authentication | Registered test user and session |
| Audio input | Test audio submitted through the API or the interface |
| Notifications | SMTP simulation and Twilio simulation paths |
| Test style | Standalone Python scripts, not pytest |
| Test files | `test_auth.py`, `test_e2e.py`, `test_pipeline.py`, `test_smtp.py`, `check_smtp.py` |

The environment is appropriate for functional testing. It is not a production-like load environment, and it does not include a separate staging database, a mock provider for every external service, or a browser automation framework. The report does not claim that the tests cover those conditions.

## 11.3 Authentication Testing

The authentication test file is `test_auth.py`. It covers the authentication area of the application. The project documentation does not enumerate every assertion in the file, so the report describes the areas that the test is expected to exercise and marks the individual results as not enumerated.

The authentication area includes registration, login, invalid credentials, session validation, profile access, password reset, and OTP verification. A functional authentication test should verify that a new user can register, that a registered user can log in, that an invalid password is rejected, that a protected route requires a session, that a valid session allows access, that a profile can be retrieved or updated, and that the reset and OTP flows behave as documented.

TABLE: 11.2 | Authentication test areas and documented status

| Test area | Expected behaviour | Documented status |
|---|---|---|
| Registration | A new user can create an account with valid details | Test file exists; individual assertions not enumerated |
| Duplicate registration | A duplicate account is rejected | Test file exists; individual assertions not enumerated |
| Login | A registered user can authenticate and receive a session | Test file exists; individual assertions not enumerated |
| Invalid login | An incorrect password is rejected | Test file exists; individual assertions not enumerated |
| Session validation | A protected route accepts a valid session and rejects a missing or expired session | Test file exists; individual assertions not enumerated |
| Profile access | An authenticated user can retrieve or update profile information | Test file exists; individual assertions not enumerated |
| Password reset | The reset flow behaves as documented | Test file exists; individual assertions not enumerated |
| OTP verification | The OTP flow behaves as documented | Test file exists; individual assertions not enumerated |

The authentication test is important because every other workflow depends on a valid session. If authentication fails, the end-to-end test cannot proceed. The documented end-to-end test includes authentication as part of its sixteen steps, which provides an additional integration-level check.

The report does not claim that the authentication test covers every security property. It does not document rate limiting, account lockout, session fixation, or token theft scenarios. These are security testing gaps, not evidence that the features are absent or present.

## 11.4 End-to-End Testing

The end-to-end test file is `test_e2e.py`. The project documentation states that it contains sixteen steps or assertions and that these assertions pass. The test exercises the workflow from authentication through audio input, job creation, pipeline execution, result retrieval, and the notification path.

The sixteen steps are not individually listed in the supplied documentation. The report therefore describes the workflow checkpoints that the test is expected to cover, based on the documented application workflow, and marks the suite-level result as documented. It does not claim a per-step pass for a step that is not separately documented.

TABLE: 11.3 | End-to-end workflow checkpoints and documented status

| Checkpoint | Expected behaviour | Documented status |
|---|---|---|
| Service availability | The backend responds to a health or status request | Covered by the end-to-end suite; suite result documented as passing |
| Registration or login | A test user can authenticate and obtain a session | Covered by the end-to-end suite; suite result documented as passing |
| Session-protected access | A protected route accepts the session | Covered by the end-to-end suite; suite result documented as passing |
| Audio submission | Test audio is accepted and stored | Covered by the end-to-end suite; suite result documented as passing |
| Job creation | An analysis job is created and a job identifier is returned | Covered by the end-to-end suite; suite result documented as passing |
| Job progress | The job status can be polled | Covered by the end-to-end suite; suite result documented as passing |
| Pipeline completion | The pipeline completes and produces a result | Covered by the end-to-end suite; suite result documented as passing |
| Transcript | The result contains a transcript field | Covered by the end-to-end suite; suite result documented as passing |
| Speaker information | The result contains speaker information | Covered by the end-to-end suite; suite result documented as passing |
| Sound events | The result contains detected sound events | Covered by the end-to-end suite; suite result documented as passing |
| Music analysis | The result contains music analysis information | Covered by the end-to-end suite; suite result documented as passing |
| Contextual understanding | The result contains a context summary | Covered by the end-to-end suite; suite result documented as passing |
| Emergency assessment | The result contains a risk score and severity | Covered by the end-to-end suite; suite result documented as passing |
| History | The completed analysis appears in history | Covered by the end-to-end suite; suite result documented as passing |
| Export | The result can be exported | Covered by the end-to-end suite; suite result documented as passing |
| Notification simulation | The notification path can be exercised without sending live messages | Covered by the end-to-end suite; suite result documented as passing |

The table is a workflow map, not a claim that each checkpoint has an independent assertion. The documented statement is that the end-to-end test contains sixteen steps or assertions and that they pass. The suite-level result is therefore the verified fact. The checkpoint list helps the reader understand what the suite is expected to exercise.

The end-to-end test is the strongest evidence in the project documentation that the main workflow is operational. It does not prove that every model produces high-quality output, that every audio format works, or that live notifications are delivered. It proves that the documented workflow can run from authentication to result in the test environment.

## 11.5 Pipeline Integration Testing

The pipeline integration test file is `test_pipeline.py`. It focuses on the interaction between the analysis stages and the assembly of the result. The test is expected to verify that the preprocessing, speech recognition, speaker analysis, sound event classification, music analysis, source separation, contextual understanding, and risk assessment stages can run in sequence and produce a structured result.

The project documentation does not enumerate the individual assertions in `test_pipeline.py`. The report therefore describes the integration areas and marks the per-assertion results as not enumerated.

TABLE: 11.4 | Pipeline integration test areas and documented status

| Integration area | Expected behaviour | Documented status |
|---|---|---|
| Preprocessing | Audio is decoded and normalized | Test file exists; individual assertions not enumerated |
| Speech recognition | A transcript is produced | Test file exists; individual assertions not enumerated |
| Speaker analysis | Speaker segments are produced | Test file exists; individual assertions not enumerated |
| Sound events | Sound event labels are produced | Test file exists; individual assertions not enumerated |
| Music analysis | Music characteristics are produced | Test file exists; individual assertions not enumerated |
| Source separation | Stems are produced and referenced | Test file exists; individual assertions not enumerated |
| Context | A contextual summary is produced | Test file exists; individual assertions not enumerated |
| Risk assessment | A score, severity, factors, evidence, reasoning, and response are produced | Test file exists; individual assertions not enumerated |
| Result assembly | The stage outputs are combined into one result | Test file exists; individual assertions not enumerated |

The integration test is important because the pipeline has many hand-offs. A unit test for a single model does not prove that the model's output can be consumed by the next stage. The integration test checks the hand-offs at a functional level. It does not measure the quality of the model outputs or the latency of the pipeline.

## 11.6 SMTP Simulation Testing

The SMTP test files are `test_smtp.py` and `check_smtp.py`. The project documentation states that SMTP delivery has been verified in simulation mode. The simulation path logs the notification action without sending a real message. This allows the notification workflow to be tested without contacting recipients.

The SMTP test area includes the construction of the email message, the connection to the SMTP configuration, the simulation branch, and the recording of the notification status. The `check_smtp.py` script appears to provide a configuration or connectivity check. The report does not claim that live email delivery has been verified, because the documentation specifically refers to simulation mode.

TABLE: 11.5 | SMTP simulation test areas and documented status

| Test area | Expected behaviour | Documented status |
|---|---|---|
| SMTP configuration | The SMTP settings can be loaded from the environment | Verified in simulation mode |
| Message construction | The email subject and body are constructed | Verified in simulation mode |
| Simulation branch | The action is logged without sending a live message | Verified in simulation mode |
| Status recording | The notification status is recorded | Verified in simulation mode |
| Live delivery | A real email is delivered through SMTP | Not documented as verified |

The distinction between simulation and live delivery is important. Simulation verifies the application logic and the safety path. It does not verify that the SMTP provider accepts the message, that the recipient address is correct, or that the message arrives. Live delivery would require a separate test with a controlled recipient and a configured provider.

## 11.7 Test Cases and Expected Results

Table 11.6 consolidates representative test cases. The status column uses the labels defined in Section 11.1. The table is not a claim that every case was executed independently. It is a summary of the documented test coverage and the gaps.

TABLE: 11.6 | Representative test cases and documented status

| ID | Test case | Expected result | Status |
|---|---|---|---|
| TC-01 | Register a new user with valid details | Account is created and the user can authenticate | Test file exists; individual result not enumerated |
| TC-02 | Register with an existing account | Duplicate registration is rejected | Test file exists; individual result not enumerated |
| TC-03 | Log in with valid credentials | Session is created and protected routes are accessible | Test file exists; individual result not enumerated |
| TC-04 | Log in with an invalid password | Login is rejected | Test file exists; individual result not enumerated |
| TC-05 | Access a protected route without a session | Request is rejected | Test file exists; individual result not enumerated |
| TC-06 | Access a protected route with a valid session | Request is accepted | Test file exists; individual result not enumerated |
| TC-07 | Submit a supported audio file | Audio is stored and a job is created | End-to-end suite documented as passing |
| TC-08 | Poll the job status | Status and progress are returned | End-to-end suite documented as passing |
| TC-09 | Retrieve a completed analysis | Result contains the expected report fields | End-to-end suite documented as passing |
| TC-10 | View the analysis in history | The analysis appears in the history list | End-to-end suite documented as passing |
| TC-11 | Exercise the notification simulation | Action is logged without a live message | Verified in simulation mode |
| TC-12 | Run the pipeline stages in sequence | Stage outputs are produced and assembled | Test file exists; individual result not enumerated |
| TC-13 | Export an analysis | A downloadable result is produced | End-to-end suite documented as passing; complete CSV coverage not documented |
| TC-14 | Access a waveform endpoint | Waveform data is returned | Not documented as fully tested |
| TC-15 | Access a separated stem endpoint | Stem audio is returned | Not documented as fully tested |
| TC-16 | Use the React interface without a backend error | Components render and handle state | No frontend component tests documented |
| TC-17 | Send a live email through SMTP | Email is delivered | Not documented as verified |
| TC-18 | Send a live SMS or voice call through Twilio | Message or call is delivered | Not documented as verified |
| TC-19 | Run the full pipeline with Gemini unavailable | The system handles the failure gracefully | Not documented as fully tested |
| TC-20 | Run the test suite with pytest | Tests are discovered and reported consistently | Standalone scripts are not pytest-based |

The table shows that the strongest documented evidence is the end-to-end suite and the SMTP simulation. The authentication and pipeline tests exist, but their individual assertions are not enumerated in the supplied documentation. The waveform, separated stem, CSV export, frontend, and live notification areas are not fully tested.

## 11.8 Documented Test Results

The documented results can be summarized as follows.

1. The end-to-end test contains sixteen steps or assertions, and the project documentation states that these assertions pass.
2. SMTP delivery has been verified in simulation mode.
3. The authentication test file exists and covers the authentication area, but the individual assertions and results are not enumerated in the supplied documentation.
4. The pipeline integration test file exists and covers the pipeline area, but the individual assertions and results are not enumerated.
5. The SMTP test and check scripts exist, and the simulation path has been verified.
6. No accuracy, precision, recall, F1-score, latency, throughput, or success-rate metrics are documented.

The results support a functional evaluation of the main workflow. They do not support a performance evaluation. The report does not claim that the system is accurate, fast, or scalable beyond what the functional tests show.

## 11.9 Testing Gaps and Limitations

The project documentation identifies several testing gaps. They are recorded here without claiming that they have been resolved.

**No dedicated unit tests for every individual service.** The pipeline has several services, but the test set does not provide a unit test for each one. This makes it difficult to isolate a failure to a specific service.

**No complete Gemini integration tests.** The contextual stage depends on an external model. The documentation does not describe a complete test of the Gemini integration, including prompt construction, response parsing, and failure handling.

**No complete CSV export tests.** The export feature exists, but the documentation does not describe a complete test of the CSV output, including columns, formatting, and edge cases.

**No complete waveform endpoint tests.** The frontend displays a waveform, but the documentation does not describe a complete test of the waveform endpoint.

**No complete separated stem endpoint tests.** The source separation module produces stems, but the documentation does not describe a complete test of the separated stem endpoint.

**No frontend component tests.** The React application has approximately twelve components, but there are no documented frontend component tests. The interface is tested through the end-to-end workflow rather than through component-level tests.

**The standalone tests do not use pytest.** The test files are standalone scripts. They are not discovered by a standard pytest runner, and they do not provide the fixtures, parametrization, and reporting that a pytest suite would provide.

TABLE: 11.7 | Documented testing gaps and their impact

| Gap | Impact | Recommended direction |
|---|---|---|
| No unit tests for every service | Failures are harder to isolate | Add service-level unit tests with fixtures and mocks |
| No complete Gemini integration tests | Contextual stage behaviour is not fully verified | Mock the Gemini API and test prompt construction, parsing, and failure handling |
| No complete CSV export tests | Export correctness is not fully verified | Add tests for columns, formatting, empty results, and special characters |
| No complete waveform endpoint tests | Waveform data correctness is not fully verified | Add endpoint tests with known audio inputs |
| No complete separated stem endpoint tests | Stem retrieval is not fully verified | Add endpoint tests for stem existence, format, and access control |
| No frontend component tests | UI regressions may go unnoticed | Add Vitest or Jest tests for key components |
| Standalone tests are not pytest-based | Test discovery and reporting are inconsistent | Migrate to pytest with a clear test layout |
| No load or security testing | Scalability and security posture are unmeasured | Add load, authentication, and authorization tests |

The gaps do not mean that the features are absent. They mean that the evidence is incomplete. A feature can be implemented and still lack a dedicated test. The report distinguishes between implementation and verification so that the reader can judge the maturity of the project.

## 11.10 Testing Recommendations

The following recommendations follow from the gaps. They are proposed improvements, not claims about the current implementation.

1. **Adopt pytest.** Convert the standalone scripts into pytest tests with fixtures for the database, the test client, and the external services.
2. **Add service-level unit tests.** Test preprocessing, speech recognition, speaker analysis, sound event classification, music analysis, source separation, contextual understanding, risk assessment, and notification dispatch independently.
3. **Mock external providers.** Use mocks for Gemini, SMTP, and Twilio so that tests are deterministic and do not contact real services.
4. **Add frontend component tests.** Use Vitest or Jest with a React testing library to test the upload, recording, progress, report, emergency panel, history, and settings components.
5. **Add endpoint contract tests.** Test the waveform, separated stem, export, history, and settings endpoints with valid and invalid inputs.
6. **Add authorization tests.** Verify that a user cannot access another user's audio, jobs, results, or settings.
7. **Add failure-path tests.** Test decoding failures, model timeouts, Gemini errors, SMTP errors, and Twilio errors.
8. **Add a continuous integration workflow.** Run the tests on every change using a service such as GitHub Actions.
9. **Record performance measurements.** If performance claims are needed, measure latency, throughput, and model accuracy with a documented dataset and environment.
10. **Document the test data.** Use a small, legally usable set of audio samples with known characteristics so that the tests are reproducible.

These recommendations are consistent with the future enhancements in Chapter 13. They would strengthen the project without changing its core design.

In conclusion, the testing evidence supports the main functional workflow and the SMTP simulation path. It does not support claims of accuracy, scalability, or complete coverage. The report presents the verified results and the gaps together so that the evaluation in Chapter 12 is grounded in evidence.

[[PAGEBREAK]]

# CHAPTER 12 – PROJECT EVALUATION

## 12.1 Evaluation Approach

The evaluation in this chapter is qualitative and evidence-based. The project documentation does not record accuracy, precision, recall, F1-score, latency, throughput, or success-rate measurements, so the report does not invent them. Instead, the evaluation considers whether the documented capabilities are implemented, how the modules work together, what the testing evidence shows, and what limitations remain.

The evaluation uses four status labels for functional areas:

- **Implemented:** the capability is described in the project documentation and is supported by the documented workflow or tests.
- **Implemented with documented limitations:** the capability exists, but the documentation records a specific issue or gap.
- **Partially evidenced:** the capability is described, but the testing evidence is incomplete.
- **Not verified:** the capability is described or implied, but no completed verification is documented.

The evaluation is not a scorecard with invented numbers. It is a structured judgement that distinguishes what the project does from what the project has proven.

## 12.2 Functional Implementation

The functional implementation covers the complete workflow from authentication to notification. Table 12.1 summarizes the evaluation.

TABLE: 12.1 | Functional evaluation of AudioMind

| Functional area | Evaluation | Evidence and notes |
|---|---|---|
| Registration and login | Implemented | Authentication module and test file are documented |
| Session management | Implemented | Approximately twenty-four-hour sessions; PBKDF2 password hashing |
| Profile, password reset, OTP, settings | Implemented with documented limitations | Features are documented; individual test assertions are not enumerated |
| Audio upload | Implemented | End-to-end suite covers audio submission |
| Microphone recording | Implemented | Browser recording is part of the frontend workflow; dedicated recording tests are not documented |
| Preprocessing and acoustic analysis | Implemented | Fallback decoding chain and acoustic features are documented |
| Speech recognition | Implemented | Whisper `whisper-base` with filtering; AssemblyAI fallback documented |
| Speaker analysis | Implemented | MFCC, agglomerative clustering, and silhouette analysis documented |
| Sound event classification | Implemented | AST over 527 AudioSet categories; sliding-window analysis documented |
| Music analysis | Implemented | HPSS, BPM, chroma, key, and genre heuristics documented |
| Source separation | Implemented | HT-Demucs two-stem and four-stem separation documented |
| Contextual understanding | Implemented with documented testing gap | Gemini 2.0 Flash is integrated; complete Gemini tests are not documented |
| Emergency risk assessment | Implemented | Multi-signal score, severity, factors, evidence, reasoning, and response documented |
| Notifications | Implemented with documented limitations | Simulation verified; live email, SMS, and voice delivery not fully verified |
| History | Implemented | Seven-table SQLite design includes analysis results and emergency events |
| Export | Partially evidenced | Export is documented; complete CSV export tests are not documented |
| Waveform and timeline | Partially evidenced | Frontend features are documented; waveform endpoint tests are not documented |
| Separated stem access | Partially evidenced | Stems are stored under `/separated`; endpoint tests are not documented |

The functional evaluation shows a broad implementation. The core analysis pipeline, the report, the risk assessment, and the simulation notification path are the strongest areas. The weaker areas are the ones where the documentation describes a feature but does not provide complete verification: live notifications, export, waveform, separated stems, and frontend components.

The evaluation also notes a usability issue in the functional area: the separated stem playback uses a hardcoded localhost URL. This means that the feature may work in local development but fail in a deployed environment. The issue is documented in Chapter 12.10 and in the known technical issues.

## 12.3 AI Model Integration

The AI model integration is the technical centre of the project. AudioMind combines five main model or library groups: Whisper for speech, AST for sound events, Demucs for source separation, Gemini for contextual understanding, and librosa with scikit-learn for music analysis and speaker clustering.

**Whisper.** Whisper `whisper-base` provides a practical speech recognition model for a multi-model pipeline. The base variant is smaller and faster than the larger variants, which is appropriate when several models must run in one job. The filtering layer addresses a known weakness of speech models: hallucinations and repeated phrases in silence, music, or noise. The AssemblyAI fallback adds resilience. The limitation is that the report does not include a word error rate or a comparison with larger Whisper variants.

**AST.** The Audio Spectrogram Transformer provides a broad sound event vocabulary through AudioSet. The 527 categories cover emergency, human, music, nature, and vehicle sounds. The sliding-window analysis adds temporal localization, which is important for the timeline and the risk assessment. The limitation is that the model's labels are probabilistic and context-dependent. A scream in a film or a song can look like a scream in a real emergency. The contextual and risk stages are designed to address this ambiguity, but they do not eliminate it.

**Demucs.** HT-Demucs provides high-quality source separation and supports two-stem and four-stem outputs. The stems are useful for focused listening and for understanding a dense mixture. The limitation is computational cost and the absence of a documented separation quality metric. The feature is implemented, but its performance is not quantified in the report.

**Gemini 2.0 Flash.** Gemini provides the contextual interpretation that turns separate labels into a narrative. It receives the transcript, speakers, events, music, acoustics, and source information, and it produces a scene description, sound interpretation, emergency assessment, and summary. The limitation is that the model is external, depends on an API key and network access, and can vary in its output. The project documentation does not describe a complete Gemini integration test or a prompt evaluation.

**librosa and scikit-learn.** These libraries provide the signal processing and clustering foundation. librosa supports HPSS, BPM, chroma, key, and acoustic features. scikit-learn supports agglomerative clustering and silhouette analysis for speaker estimation. The limitation is that the speaker estimate is a heuristic and can be wrong when speakers overlap or the audio is noisy.

The integration of these models is a genuine contribution. The project does not simply run each model in isolation; it connects their outputs through a shared result and a contextual stage. The evaluation should credit the integration while acknowledging that the quality of the combined output depends on the quality of each component and on the prompt and scoring logic.

## 12.4 Audio Processing

The audio processing layer addresses a practical problem: audio files come in many formats and conditions. The fallback chain of FFmpeg, soundfile, librosa, and pydub is a sensible design. It increases the chance that a file can be decoded without requiring the user to convert it manually. The normalization to WAV provides a common input for the models.

The acoustic analysis adds descriptive features: BPM, harmonic ratio, spectral centroid, frequency bands, and energy. These features support the report and the risk assessment. They are not a substitute for the model outputs, but they provide a numerical description that can help explain a classification.

The music analysis layer uses HPSS, tempo, chroma, key, and genre heuristics. It is useful for describing the recording and for the mitigation logic. The source separation layer uses HT-Demucs to produce stems. The combination of music analysis and source separation gives the user a richer view of the recording than a transcript alone.

The limitations are the absence of quantitative audio quality metrics, the dependence on model and library versions, and the computational cost of the heavier models. The report does not claim that the preprocessing handles every possible format or that the separation is perfect. It describes the design and the documented fallbacks.

## 12.5 Emergency Assessment

The emergency assessment is the most distinctive part of AudioMind. It combines emergency-related AST labels, distress-related transcript keywords, acoustic energy, the Gemini assessment, and music-related mitigation factors. It produces a score from 0 to 100, a severity level, risk factors, supporting evidence, reasoning, and a recommended response.

The strength of this design is that it is multi-signal and explainable. A single label or keyword is not enough to determine severity. The system records the factors and evidence, which allows the user to inspect the basis of the assessment. The severity bands provide a simple way to communicate the result: PEACEFUL, INFO, WARNING, and CRITICAL.

The limitation is that the assessment is heuristic. The project documentation does not specify the exact weights, thresholds, or calibration procedure. There is no documented validation against a labelled emergency dataset, no precision or recall measurement, and no clinical or operational certification. The Gemini assessment introduces variability because it depends on an external model and a prompt. The music mitigation can reduce sensitivity to high energy, but it could also suppress a real emergency that happens during a musical performance. The system is therefore a decision-support tool, not an autonomous emergency detector.

The explainability is a meaningful contribution even though the assessment is not validated. A user can see why the system raised a WARNING or CRITICAL, and a reviewer can compare the evidence with the recording. This is more useful than a binary label, provided the user understands the limitations.

## 12.6 User Interface

The frontend is built with React 19, Vite 8, lucide-react, and a custom Vanilla CSS design system. It covers registration, login, upload, recording, progress, waveform, timeline, report, emergency panel, history, export, and settings. The interface is designed around the user's workflow rather than the backend's module structure.

The strengths of the interface are the breadth of the workflow and the layered presentation. The user can start with a summary, inspect the transcript and timeline, review the sound events and music analysis, and then examine the emergency assessment. The waveform and timeline help correlate the model outputs with the audio. The emergency panel makes the risk assessment visible.

The limitations are documented. The separated stem playback uses a hardcoded localhost URL. The password toggle is missing a CSS class. Some exported API functions are unused. There is no request cancellation with AbortController, and blob URLs are not consistently revoked. There is no dedicated React error boundary. The interface also polls health and job status frequently, which adds load. These issues do not prevent the main workflow from functioning, but they reduce polish and production readiness.

The absence of frontend component tests is a verification gap. The interface is exercised through the end-to-end workflow, but individual components are not tested in isolation. A regression in a component could go unnoticed if the end-to-end path does not cover it.

## 12.7 Database Functionality

The database design uses seven tables: users, sessions, audio_records, jobs, analysis_results, emergency_events, and user_settings. The separation of identity, access, audio metadata, job state, analysis results, emergency events, and settings is logical. It supports the history feature and the notification workflow.

The use of SQLite and aiosqlite is appropriate for a single-instance prototype. The database is easy to deploy, and the asynchronous access fits the FastAPI event loop. The inline schema migration checks provide a pragmatic way to handle schema evolution.

The limitations are the lack of a documented column-level schema, the limited write concurrency of SQLite, the absence of a formal migration framework, and the lack of a documented retention or deletion policy. The report describes the logical design rather than asserting exact columns. A production implementation would benefit from PostgreSQL, a versioned schema, explicit foreign keys, and a data retention plan.

## 12.8 Notification Workflow

The notification workflow supports email through SMTP/Gmail, SMS through Twilio, and voice calls through Twilio Voice. It supports Medical, Police, and Fire/Rescue categories and simulation and live modes. The simulation mode is verified, which is important because it allows the workflow to be tested without contacting real recipients.

The strength of the workflow is the integration between the risk assessment and the response. The user does not have to move to a separate tool to send an alert. The emergency event records the notification status, which supports audit and review.

The limitations are the dependence on external providers, the lack of verified live delivery in the documentation, and the absence of a complete delivery retry or escalation policy. The system does not automatically contact public emergency services. The notification defaults may contain developer-specific contact information in some configurations, which is a documented issue that should be removed before deployment.

## 12.9 Security Evaluation

The security implementation includes PBKDF2-HMAC-SHA256 password hashing with approximately 100,000 iterations, session-based authentication with approximately twenty-four-hour expiry, and environment variables for API keys and provider credentials. These are appropriate baseline choices for a prototype.

The limitations are significant. The project does not document rate limiting, account lockout, multi-factor authentication, a formal secrets manager, or a complete authorization test. The exact session token storage and transport mechanism are not described. The database file and the uploaded audio depend on the hosting environment for protection. The retention and deletion policy is not documented. These gaps mean that the system should not be treated as production-ready for sensitive deployments without additional security work.

The separation of the frontend from the model credentials is a positive design choice. The backend holds the secrets, and the frontend receives only the data it needs. This reduces the exposure of API keys. However, the security of the backend depends on the deployment configuration and on the absence of injection, authorization, and session vulnerabilities. The report does not claim that a security audit has been performed.

## 12.10 System Limitations

The project documentation identifies eleven known technical issues. They are recorded below without claiming that they have been resolved.

1. **Hardcoded localhost URL for separated stem playback.** The frontend may use a localhost URL, which fails when the application is deployed.
2. **Missing CSS class for the password toggle.** The password visibility control may not be styled correctly.
3. **Developer-specific contact information in some notification defaults.** Default recipient details may need to be removed or configured.
4. **Some exported API functions are unused.** The frontend API layer contains functions that are not called, which adds maintenance overhead.
5. **Monolithic `main.py` with approximately thirty-one route handlers.** The backend file is large and mixes concerns.
6. **No request cancellation using AbortController.** In-flight requests are not cancelled when the user navigates away or starts a new request.
7. **Blob URL cleanup risk.** `URL.revokeObjectURL()` is not used consistently, which can leak memory.
8. **Frequent health and job status polling.** Polling adds load and may not reflect status changes immediately.
9. **No dedicated React error boundary.** A component error can break a larger part of the interface.
10. **API keys and credentials must be protected through environment configuration.** A misconfiguration could expose secrets.
11. **FastAPI BackgroundTasks may not be suitable for large-scale production workloads.** The work runs in the application process and lacks the isolation of a dedicated queue.

TABLE: 12.2 | Documented limitations and their practical impact

| Limitation | Practical impact | Mitigation direction |
|---|---|---|
| Hardcoded localhost stem URL | Stem playback may fail in deployment | Use a configurable API base URL |
| Missing password toggle CSS | Inconsistent login interface | Add the missing class and style |
| Developer-specific notification defaults | Messages may go to the wrong recipient | Remove defaults and require configuration |
| Unused API functions | Maintenance overhead and confusion | Remove or document unused functions |
| Monolithic main file | Harder to navigate and test | Refactor into router packages |
| No AbortController | Wasted requests and stale UI updates | Add request cancellation |
| Blob URL cleanup risk | Memory growth in long sessions | Revoke object URLs after use |
| Frequent polling | Extra load and delayed updates | Use WebSockets or adaptive polling |
| No React error boundary | A component error can break the page | Add an error boundary |
| Secret configuration risk | Credential exposure if misconfigured | Use a secrets manager and deployment checks |
| BackgroundTasks scaling | Limited suitability for large workloads | Use a dedicated task queue |

The limitations are not equally severe. The hardcoded localhost URL and the notification defaults can affect deployment and safety. The monolithic main file and the unused API functions affect maintainability. The polling and blob URL issues affect performance and resource usage. The report treats them as a prioritized list rather than as a single pass or fail judgement.

## 12.11 Overall Assessment

AudioMind is a substantial academic project that demonstrates the integration of multiple audio intelligence models into a complete web application. Its strongest contributions are the nine-stage pipeline, the contextual interpretation with Gemini, the explainable multi-signal risk assessment, the multi-channel notification workflow, and the full-stack user interface. The project goes beyond a model demonstration by including authentication, job tracking, history, export, and settings.

The project is not a production-ready emergency response system. It lacks quantitative validation, live notification verification, complete test coverage, and several security and scalability controls. The risk assessment is heuristic and has not been calibrated against a labelled emergency dataset. The system should be used as a decision-support and research prototype, not as a substitute for emergency services or professional judgement.

The evaluation is therefore positive but qualified. The project achieves its main objective: it shows how audio intelligence and emergency detection can be combined in one explainable workflow. It also exposes the engineering and validation work that would be required to turn the prototype into a dependable operational system. Chapter 13 summarizes the contributions and the future enhancements that would address the limitations.

[[PAGEBREAK]]

# CHAPTER 13 – CONCLUSION AND FUTURE ENHANCEMENTS

## 13.1 Conclusion

AudioMind was developed to address a practical gap between audio intelligence and safety monitoring. A complex recording contains speech, speakers, environmental sounds, music, acoustic characteristics, and mixed sources. Understanding it usually requires several separate tools and a manual effort to combine their outputs. AudioMind integrates these capabilities into a single web application, runs a nine-stage analysis pipeline, produces a contextual interpretation, assesses emergency risk with multiple signals, and supports notifications through email, SMS, and voice calls.

The project demonstrates that a multi-model audio pipeline can be orchestrated behind a conventional web architecture. React 19 and Vite 8 provide the user interface. FastAPI, Uvicorn, Pydantic, and python-dotenv provide the application layer. SQLite and aiosqlite provide persistence. Whisper, AST, Demucs, Gemini 2.0 Flash, librosa, and scikit-learn provide the audio intelligence. SMTP/Gmail and Twilio provide the response channels. The backend exposes approximately thirty-one route handlers, contains approximately ten specialized service modules, and stores data in seven main tables.

The most important outcome is not a single model result. It is the workflow. A user can authenticate, upload or record audio, start an analysis, follow its progress, read a structured report, inspect the evidence behind an emergency assessment, review the result in history, export it, and send a notification if required. The workflow is supported by a job model, a shared analysis result, and a database that separates identity, access, audio metadata, job state, results, emergency events, and settings.

The project also demonstrates the value of explainability. The emergency assessment is not a single opaque label. It combines emergency-related AST labels, distress-related transcript keywords, acoustic energy, the Gemini assessment, and music-related mitigation factors. It produces a score from 0 to 100, a severity level, risk factors, supporting evidence, reasoning, and a recommended response. This structure allows a user to understand why the system reached its conclusion, even when the conclusion is uncertain.

The project has clear limitations. It has not been validated against a labelled emergency dataset, and it does not report accuracy, precision, recall, F1-score, latency, or throughput. The risk assessment is heuristic and depends on the quality of the models and the prompt. Live notifications have not been fully verified in the documentation. The testing set has gaps, including the absence of dedicated unit tests for every service, complete Gemini integration tests, complete CSV export tests, complete waveform and separated stem endpoint tests, frontend component tests, and a pytest-based test runner. The backend is monolithic, SQLite and BackgroundTasks limit scalability, and several frontend and security issues remain. These limitations are documented rather than hidden.

In conclusion, AudioMind is a technically ambitious and coherent prototype. It shows how audio intelligence can be organized into a complete application and how an emergency assessment can be made explainable and actionable. It also shows the distance between a working prototype and a validated operational system. That distance is the subject of the future enhancements below.

## 13.2 Main Contributions

The main contributions of the project can be summarized as follows.

**1. An integrated audio intelligence workflow.** AudioMind combines speech recognition, speaker analysis, sound event classification, music analysis, source separation, contextual understanding, risk assessment, and notification into one application. The integration is the primary contribution, because the individual models are existing technologies.

**2. A nine-stage pipeline with explicit hand-offs.** The pipeline defines the order of the stages and the data that moves between them. The normalized audio feeds the perception stages, their outputs feed the contextual stage, and the contextual and safety signals feed the risk assessment. This structure makes the system understandable and extensible.

**3. An explainable emergency risk assessment.** The risk assessment produces a score, severity, factors, evidence, reasoning, and a recommended response. The multi-signal design is more informative than a binary classifier, and the explanation supports trust and review.

**4. A multi-channel notification workflow.** The system supports email, SMS, and voice notifications through SMTP/Gmail and Twilio, with Medical, Police, and Fire/Rescue categories. Simulation mode allows the workflow to be tested without contacting real recipients.

**5. A complete full-stack application.** The project includes authentication, sessions, profile management, password reset, OTP verification, settings, audio upload, microphone recording, progress, waveform, timeline, report, emergency panel, history, and export. It is an application, not only a model demonstration.

**6. A documented evaluation.** The report records the verified tests, the documented test results, the testing gaps, the known technical issues, and the limitations. This honesty is itself a contribution because it makes the project's maturity clear.

**7. A foundation for future work.** The modular service structure, the seven-table database, and the pipeline design provide a basis for the enhancements listed in Section 13.7.

## 13.3 Integration of AI Technologies

The integration of AI technologies is the technical core of AudioMind. Each model contributes a different view of the recording.

Whisper provides the linguistic view. It converts speech into text and produces segment timestamps. The filtering layer removes common hallucinations and repetitions, which improves the quality of the transcript that is passed to the contextual stage.

AST provides the environmental view. It classifies sound events across 527 AudioSet categories and localizes them with a sliding window. The labels describe what else is happening in the recording, which is essential for interpreting speech and acoustic energy.

Demucs provides the source view. It separates the mixture into vocals, drums, bass, and other components. The stems allow the user to listen to a specific component and help explain the structure of a dense recording.

Gemini provides the contextual view. It receives the outputs of the earlier stages and produces a scene description, a sound interpretation, an emergency assessment, and a summary. It converts a collection of labels into a narrative that a human can review.

librosa and scikit-learn provide the signal and clustering view. librosa supports HPSS, BPM, chroma, key, and acoustic features. scikit-learn supports MFCC clustering and silhouette analysis for speaker estimation.

The integration is not a simple concatenation. The outputs are normalized, stored in a shared result, and passed to the contextual stage in a structured form. The risk assessment then combines the safety-relevant signals. The design allows a model to be replaced or extended without rewriting the entire application, provided the interface and the result structure are preserved.

The integration also introduces dependencies and failure modes. A model may be unavailable, slow, or inaccurate. The system includes fallbacks for decoding and speech recognition, and it records job errors. It does not provide a complete retry or partial-result policy for every stage. This is a limitation that future work should address.

## 13.4 Explainable Emergency Assessment

The explainable emergency assessment is the most distinctive contribution. A conventional emergency detector might output a label or a probability. AudioMind outputs a structured assessment: a score from 0 to 100, a severity level, risk factors, supporting evidence, reasoning, and a recommended response.

The score is mapped to four severity levels. PEACEFUL (0–20) indicates no meaningful indication of emergency. INFO (21–40) indicates some signals without strong context. WARNING (41–70) indicates a possible emergency that requires review. CRITICAL (71–100) indicates strong combined evidence and recommends immediate review and notification.

The assessment combines five signal groups: emergency-related AST labels, distress-related transcript keywords, acoustic energy, the Gemini assessment, and music-related mitigation. The combination is designed to reduce reliance on a single signal. A scream label, a distress phrase, and a sudden energy increase are more concerning together than any one of them alone. A music context can explain high energy or harmonic content, but it does not automatically suppress the other signals.

The explanation is important for three reasons. First, it supports trust: the user can see why the system reached its conclusion. Second, it supports review: a reviewer can compare the evidence with the recording and decide whether the assessment is plausible. Third, it supports improvement: the factors and evidence can be used to refine the scoring logic and the prompts.

The assessment is not validated. The project documentation does not specify the exact weights, thresholds, or calibration procedure, and it does not report accuracy or error rates. The system should therefore be used as decision support, not as an autonomous emergency detector. The explainability makes the assessment more useful, but it does not make it correct.

## 13.5 Practical Applications

AudioMind is a prototype, not an officially deployed or clinically validated system. The following application areas are potential uses that are consistent with the documented capabilities. They should not be read as claims that the system has been deployed in these settings or validated for them.

**Emergency monitoring.** The system could support the review of audio recordings for signs of distress, alarms, crashes, or other emergency-related sounds. It could help a human reviewer prioritize recordings and prepare a response.

**Public safety.** The system could be used in a control room or an incident review workflow to organize audio evidence and highlight possible risks. It would need operational validation, clear procedures, and integration with the organization's response process.

**Smart security.** The system could complement video or sensor monitoring by providing an audio dimension: speech, sound events, and context. It would need privacy safeguards and a clear policy for recording and retention.

**Healthcare-related audio monitoring.** The system could support the review of audio in care settings, such as detecting calls for help or unusual sounds. This is a sensitive application that would require clinical validation, privacy compliance, and careful handling of false alarms. The current project has not been clinically validated.

**Assistive technology.** The system could help a user understand a recording by providing a transcript, a summary, and a risk assessment. It could support accessibility for people who have difficulty hearing or processing audio.

**Audio intelligence.** The system could be used for media analysis, research, or content review. The transcript, speaker segments, sound events, music analysis, and separated stems provide a rich description of a recording.

**Safety monitoring.** The system could support the monitoring of recorded audio in workplaces, public spaces, or remote settings. It would need a clear policy for consent, retention, and escalation.

**Incident analysis.** The system could help reviewers reconstruct an incident from audio evidence. The history, timeline, and emergency events provide a structured record.

In each application, the system should be presented as a decision-support tool. It should not be used as the sole basis for an emergency response, and it should not be used in a setting where a false negative could have serious consequences without human oversight.

## 13.6 Current Limitations

The current limitations are summarized below. They are discussed in more detail in Chapter 12.

**No quantitative validation.** The project does not report accuracy, precision, recall, F1-score, latency, or throughput. The evaluation is qualitative.

**Heuristic risk assessment.** The exact weights and thresholds are not documented, and the assessment has not been calibrated against a labelled emergency dataset.

**Incomplete test coverage.** There are no dedicated unit tests for every service, no complete Gemini integration tests, no complete CSV export tests, no complete waveform or separated stem endpoint tests, no frontend component tests, and the standalone tests are not pytest-based.

**Live notification verification.** SMTP simulation has been verified, but live email, SMS, and voice delivery are not fully verified in the documentation.

**Scalability constraints.** SQLite and FastAPI BackgroundTasks are suitable for a prototype but not for large-scale production workloads.

**Monolithic backend.** The main file is approximately 981 lines with approximately thirty-one route handlers. It would benefit from a router-based refactor.

**Frontend issues.** The separated stem playback uses a hardcoded localhost URL, the password toggle is missing a CSS class, blob URLs are not consistently revoked, there is no AbortController cancellation, and there is no dedicated React error boundary.

**Security gaps.** The project does not document rate limiting, multi-factor authentication, a formal secrets manager, or a complete retention and deletion policy.

**Deployment documentation.** The backend API URL is documented, but the public frontend URL and the repository URL are not. The report does not invent them.

These limitations do not invalidate the project. They define its maturity and the work required to move from a prototype to an operational system.

## 13.7 Future Enhancements

The project documentation identifies fourteen future enhancements. They are listed in Table 13.1 and explained below.

TABLE: 13.1 | Documented future enhancements for AudioMind

| Enhancement | Purpose |
|---|---|
| Whisper-large and advanced speaker diarization | Improve transcription and speaker accuracy |
| Real-time audio streaming using WebSockets | Support continuous monitoring and live progress |
| PostgreSQL migration | Improve concurrency, integrity, and scalability |
| Docker and Docker Compose | Standardize development and deployment |
| CI/CD using GitHub Actions | Automate testing and delivery |
| Frontend testing using Vitest or Jest | Verify React components and interactions |
| API rate limiting | Protect the backend and external providers |
| Multi-language support | Serve users and audio in multiple languages |
| React Native mobile application | Provide a mobile client |
| Advanced dashboard analytics | Summarize trends and system usage |
| Refactor backend into separate router packages | Reduce the size and complexity of the main file |
| React error boundaries | Prevent component errors from breaking the page |
| AbortController request cancellation | Cancel stale requests and reduce load |
| Blob URL cleanup | Release object URLs and avoid memory growth |

**1. Whisper-large and advanced speaker diarization.** A larger Whisper model could improve transcription quality, especially for accented speech and noisy audio. Advanced diarization could improve speaker segmentation and handle overlapping speech more effectively. The trade-off is higher computational cost.

**2. Real-time audio streaming using WebSockets.** The current workflow is job-based and uses polling. WebSockets could provide continuous progress updates and support live audio monitoring. This would require changes to the backend, the frontend, and the job model.

**3. PostgreSQL migration.** PostgreSQL would provide better concurrency, stronger integrity constraints, and a more scalable database layer than SQLite. The migration would require schema definition, data migration, and updates to the aiosqlite-based data access code.

**4. Docker and Docker Compose.** Containerization would standardize the development and deployment environment, including the Python dependencies, FFmpeg, and the model runtime. Docker Compose could orchestrate the backend, the frontend, and a database service.

**5. CI/CD using GitHub Actions.** A continuous integration and delivery pipeline would run the tests on every change, build the frontend, and deploy the backend. This would improve reproducibility and reduce manual release work.

**6. Frontend testing using Vitest or Jest.** Component tests would verify the upload, recording, progress, report, emergency panel, history, and settings components. They would complement the end-to-end tests and catch UI regressions.

**7. API rate limiting.** Rate limiting would protect the backend and the external providers from abuse and accidental overload. It would be especially important for authentication and analysis endpoints.

**8. Multi-language support.** Multi-language support would allow users to interact with the interface and analyse audio in different languages. It would require interface localization and, potentially, multilingual speech recognition and contextual prompts.

**9. React Native mobile application.** A mobile client would allow users to record audio and receive notifications on a phone. It would require a separate frontend and a secure API integration.

**10. Advanced dashboard analytics.** A dashboard could summarize analysis volume, severity distribution, notification outcomes, and system usage. It would help operators understand trends and prioritize work.

**11. Refactor backend into separate router packages.** The main file is approximately 981 lines with approximately thirty-one route handlers. Separating the routes into authentication, audio, jobs, reports, emergency, and notification packages would improve maintainability and testability.

**12. React error boundaries.** An error boundary would catch component errors and display a fallback interface instead of breaking the page. This would improve resilience and user experience.

**13. AbortController request cancellation.** Request cancellation would stop stale requests when the user navigates away or starts a new analysis. It would reduce load and prevent outdated responses from updating the interface.

**14. Blob URL cleanup.** Consistent use of `URL.revokeObjectURL()` would release memory used by audio blobs and prevent leaks in long sessions.

These enhancements address the main technical and operational limitations of the project. They do not replace the need for validation. A future version should also include a labelled evaluation dataset, a calibration study for the risk assessment, a security review, and a live notification test with controlled recipients.

## 13.8 Concluding Remarks

AudioMind shows that audio intelligence and emergency detection can be combined in a single explainable workflow. The project integrates speech recognition, speaker analysis, sound event classification, music analysis, source separation, contextual understanding, risk assessment, and notification. It provides a complete user interface, a persistent history, and a documented evaluation.

The project is a prototype, and its limitations are real. The risk assessment is heuristic, the test coverage is incomplete, live notifications are not fully verified, and the system has not been validated for emergency response. These limitations do not diminish the value of the design. They define the next stage of the work.

The most important lesson is that integration and explanation matter as much as model selection. A collection of accurate models is not automatically a useful system. A useful system organizes the outputs around the user's questions, shows the evidence behind its conclusions, and supports a controlled response. AudioMind is a step toward that system.

[[PAGEBREAK]]

# CHAPTER 14 – PROJECT LINK AND QR CODE

## 14.1 Deployment Overview

AudioMind is deployed as a split application. The backend is hosted on Render.com, and the frontend is a Vite-built static application. The database is a file-based SQLite database named `audio_intelligence.db`. The backend serves the API and the static resource paths `/uploads` and `/separated`.

The development environment uses two processes. The backend runs with the command `uvicorn main:app --reload --port 8000`. The frontend runs with `npm run dev` and is available on port 5173. In production, the frontend is built with Vite and served as static assets, while the backend runs as a Python web service on Render.com.

The deployment is documented at the level of the backend API and the technology stack. The project documentation does not provide a public frontend URL or a source repository URL. This report does not invent either. It distinguishes the documented backend endpoint from a user-facing website so that the reader does not mistake one for the other.

TABLE: 14.1 | Documented deployment information

| Item | Documented value |
|---|---|
| Backend hosting | Render.com |
| Backend API base URL | `https://final-project-s35o.onrender.com/api` |
| Frontend build | Vite production build |
| Frontend development port | 5173 |
| Backend development command | `uvicorn main:app --reload --port 8000` |
| Frontend development command | `npm run dev` |
| Database | SQLite, file `audio_intelligence.db` |
| Static resources | `/uploads` and `/separated` |
| Public frontend URL | Not documented |
| Source repository URL | Not documented |

## 14.2 Backend API Endpoint

The documented backend API base URL is:

> `https://final-project-s35o.onrender.com/api`

This URL is the base path for the backend API. It is an application programming interface, not a public frontend website. A request to the base path may return an API-level response or a not-found response, because the base path is a prefix rather than a user-facing page. The individual API categories are described in Chapter 7: authentication, profile, user settings, audio intelligence, analysis jobs, history, export, emergency alerts, and notifications.

The API is intended to be used by the AudioMind frontend and by authorized clients. It is not a public data service. Access to protected operations requires a valid session. The backend holds the Gemini, SMTP, and Twilio credentials; the client does not receive them.

The base URL should be treated as a deployment detail. If the backend is redeployed to a different host or path, the frontend configuration must be updated. The project documentation does not describe a formal environment configuration file for the frontend, so the report does not assert one.

## 14.3 Accessing the API

The API can be accessed by an authorized client that follows the documented workflow. The client authenticates, obtains a session, submits audio, creates a job, polls the job status, retrieves the report, and optionally triggers a notification. The API returns JSON responses for the application data and serves audio resources from the static paths.

A browser request to the base URL is not a substitute for the frontend. The frontend provides the registration, login, upload, recording, progress, report, history, export, and settings screens. The API provides the data and operations behind those screens. The two parts are deployed separately.

The documented production URL is the backend API endpoint. The report does not provide a frontend deployment URL because none is documented. It also does not provide a GitHub repository URL because none is documented. A reader who needs the frontend should use the project's deployment configuration or the local development commands.

## 14.4 QR Code

Figure 14.1 contains a QR code for the documented backend API base URL. The QR code encodes the same URL that is stated in Section 14.2. It is provided as a convenience for a reader who wants to open the API endpoint on a mobile device or a QR-capable browser.

FIGURE: 14.1 | images/figure_14_1.png | QR code for the documented AudioMind backend API endpoint

Figure 14.1 presents a QR code for the documented AudioMind backend API endpoint. The code encodes `https://final-project-s35o.onrender.com/api`. Scanning the code opens the backend API base path, not the frontend application.

The QR code is included only because the backend API URL is documented. It does not imply that the endpoint is a public website, that it displays the application interface, or that it grants access to protected data. A request to the base path may return an API response or a not-found response, depending on how the backend handles the root of the API prefix.

The QR code should not be confused with a project repository or a frontend link. The report does not generate a QR code for an undocumented URL. If a public frontend or repository is created in the future, a separate QR code can be added after the URL is verified.

## 14.5 Deployment Verification Notes

The deployment information in this chapter is limited to what the project documentation supports. The backend is documented as hosted on Render.com, and the API base URL is documented. The frontend is documented as a Vite-built static application, but its public URL is not documented. The database is documented as a SQLite file, and the static resource paths are documented.

Several deployment details are not documented and are therefore not asserted. These include the exact Render service configuration, the environment variable names and values, the frontend hosting provider, the domain name, the TLS configuration, the backup policy, and the monitoring setup. A production deployment would need these details, but the report does not invent them.

The backend API base URL returned a not-found response when accessed directly during the preparation of this report. This is consistent with an API prefix that does not define a page at its root. It is not evidence that the API is unavailable, because the documented routes are below the prefix. The report therefore describes the URL as the documented API base and does not claim that the base path is a browsable page.

The deployment section should be read together with the limitations in Chapter 12. The project is a prototype, and its deployment is a demonstration of the architecture rather than a certified production service. The backend URL is a real documented endpoint, but the system's safety claims remain bounded by the validation and testing gaps described in this report.

[[PAGEBREAK]]

# APPENDIX I – RESULTS AND SCREENSHOTS

## A1.1 Purpose and Availability

This appendix documents the user interface of AudioMind through screenshots captured from the running application. Screenshot image files are present in the project workspace under report_src/images/. Captured screens are inserted under their corresponding sections with the suggested captions. Where a dedicated screenshot was not captured, the section notes that the image is not available. Personal information, API keys, and real recipient details were not present in the demo data used for capture.

The descriptions are based on the documented frontend functionality: registration, login, audio upload, microphone recording, processing, waveform and timeline, analysis report, emergency panel, notification interface, and history. They describe the purpose and the expected elements of each screen so that screenshots can be captured from the running application and inserted later without changing the report's structure.

TABLE: A1.1 | Screenshot inventory and availability

| Section | Screen | Purpose | Image status |
|---|---|---|---|
| A1.2 | Login page | Authenticate an existing user | screenshot_login.png |
| A1.3 | Registration page | Create a new account | screenshot_register.png |
| A1.4 | Audio upload page | Submit an audio file for analysis | screenshot_workspace.png |
| A1.5 | Audio recording page | Record audio through the microphone | screenshot_recording.png |
| A1.6 | Processing interface | Show job progress and status | Not available |
| A1.7 | Audio timeline | Align transcript, speakers, events, and music | Not available |
| A1.8 | Analysis report | Present the structured analysis | screenshot_report_overview.png |
| A1.9 | Emergency panel | Present risk score, severity, evidence, and response | screenshot_report_context.png |
| A1.10 | Notification interface | Configure and review notifications | screenshot_settings.png |
| A1.11 | History page | Review previous analyses | screenshot_history.png |

The suggested captions use the prefix "Figure A1.x" so that they are numbered consistently. Captured screenshots have been inserted under their corresponding sections below; sections without a dedicated capture are marked as not available.

## A1.2 Login Page

**Suggested caption:** Figure A1.1 – Login page of AudioMind.

FIGURE: A1.1 | images/screenshot_login.png | Login page of AudioMind.

**Screen description.** The login page is the entry point for an existing user. It presents the AudioMind identity, a form for the username or email and password, a password visibility control, a login action, and a link to the registration page. The page may also provide a password reset or OTP entry point, because those features are documented in the authentication module.

The page should communicate that the application analyses audio and assesses emergency risk, but it should not imply that the system replaces emergency services. The visual style follows the custom Vanilla CSS design system, with a restrained color palette, clear typography, and a focused form layout. Validation messages appear near the relevant field or in a form-level message area.

The login page is connected to the authentication API. On success, the user receives a session and is taken to the main application. On failure, the page displays an error without revealing whether the username or the password was incorrect.

## A1.3 Registration Page

**Suggested caption:** Figure A1.2 – Registration page of AudioMind.

FIGURE: A1.2 | images/screenshot_register.png | Registration page of AudioMind.

**Screen description.** The registration page allows a new user to create an account. It presents fields for the required identity and credential information, a password visibility control, a registration action, and a link back to the login page. The form validates the input before submitting it to the backend.

The page should explain the purpose of the account and the kind of data the application will store. Because AudioMind processes audio and transcripts, the registration flow should make the privacy expectations clear. The project documentation does not describe a separate consent screen, so the report does not claim that one exists.

On success, the user is either logged in automatically or redirected to the login page, depending on the implementation. On failure, the page displays a clear error, such as a duplicate account or an invalid field.

## A1.4 Audio Upload Page

**Suggested caption:** Figure A1.3 – Audio upload page of AudioMind.

FIGURE: A1.3 | images/screenshot_workspace.png | Audio upload page of AudioMind.

**Screen description.** The audio upload page is the main input screen for file-based analysis. It presents a file selection control, the selected file name and metadata, an optional title or description field, and an action to start the analysis. It may also show a short explanation of the supported formats and the analysis pipeline.

The page should make the two input paths clear: upload a file or record audio. The upload path is appropriate for existing recordings, while the recording path is appropriate for a live capture. The page should show validation errors if the file is missing, unsupported, or too large.

After submission, the page transitions to the processing view. The backend stores the audio, creates an audio record and a job, and returns a job identifier. The frontend uses the identifier to poll the job status.

## A1.5 Audio Recording Page

**Suggested caption:** Figure A1.4 – Audio recording page of AudioMind.

FIGURE: A1.4 | images/screenshot_recording.png | Audio recording page of AudioMind.

**Screen description.** The recording page allows the user to capture audio through the browser microphone. It presents a recording control, a timer or duration indicator, a level or waveform display, a stop control, a playback control, and an action to submit the recording for analysis.

The page depends on the browser's microphone permission. If permission is denied, the page should explain the problem and suggest the upload path as an alternative. The recording is stored and processed in the same way as an uploaded file.

The page should make the recording state visible: idle, recording, stopped, and ready to submit. It should also allow the user to discard a recording and start again. The exact recording format and browser support are implementation details that are not fully documented.

## A1.6 Processing Interface

**Suggested caption:** Figure A1.5 – Processing interface of AudioMind.

**Image status:** Not available in the supplied workspace.

**Screen description.** The processing interface appears after the user submits audio. It shows the analysis job status and progress. It may display a stage indicator, a progress bar, a spinner, and a message that explains what the system is doing. It should also handle the completed and failed states.

The interface is connected to the job status API. The frontend polls the backend while the pipeline runs. The processing view should not imply that the analysis is instantaneous; deep learning inference and source separation can take time. If a stage fails, the interface should show an error and allow the user to return to the input screen or retry.

The processing interface is an important part of the user experience because it bridges the gap between submission and the report. Without it, the user would have to wait without feedback.

## A1.7 Audio Timeline

**Suggested caption:** Figure A1.6 – Audio waveform and multi-track timeline of AudioMind.

**Image status:** Not available in the supplied workspace.

**Screen description.** The audio timeline presents the recording along a horizontal time axis. It may include a waveform, a transcript track, a speaker track, a sound event track, and a music or acoustic track. The tracks are aligned so that the user can see what was happening at the same time.

The timeline is one of the most useful views in the application because it turns separate model outputs into a coherent temporal picture. A user can see that a speaker segment overlaps with a sound event, or that a change in acoustic energy coincides with a transcript segment. The timeline should support playback and seeking, and it should highlight the selected segment.

The timeline depends on the timestamps produced by the speech, speaker, sound event, and music stages. If a stage does not produce timestamps, its information may be shown in a summary panel rather than on the timeline.

## A1.8 Analysis Report

**Suggested caption:** Figure A1.7 – Analysis report of AudioMind.

FIGURE: A1.7 | images/screenshot_report_overview.png | Analysis report of AudioMind.

**Screen description.** The analysis report presents the complete result of the pipeline. It is organized into sections: audio information, transcript, speaker segments, sound events, music analysis, acoustic features, separated sources, contextual understanding, emergency risk, severity, risk factors, supporting evidence, reasoning, and recommended response.

The report should be readable from a summary to the details. A user should be able to understand the main finding quickly and then inspect the evidence. The report may include expandable sections, tabs, or cards. The exact layout is not documented, but the documented content fields indicate a layered structure.

The report is connected to the analysis result API and the history. It can be reopened later, and it can be exported. The report should distinguish between model outputs and the system's interpretation so that the user knows which parts are extracted and which parts are inferred.

## A1.9 Emergency Panel

**Suggested caption:** Figure A1.8 – Emergency risk panel of AudioMind.

FIGURE: A1.8 | images/screenshot_report_context.png | Emergency risk panel of AudioMind.

**Screen description.** The emergency panel presents the risk assessment. It shows the risk score, the severity level, the emergency category, the risk factors, the supporting evidence, the reasoning, and the recommended response. It may also show the notification status and the available notification actions.

The panel should use the severity scale consistently: PEACEFUL (0–20), INFO (21–40), WARNING (41–70), and CRITICAL (71–100). It should make clear that the assessment is decision support, not a certified emergency determination. The evidence should be traceable to the transcript, sound events, acoustic features, and contextual interpretation.

The panel is connected to the emergency event and notification APIs. In simulation mode, the notification action should be clearly labelled as a simulation. In live mode, the action should require the configured credentials and recipients.

## A1.10 Notification Interface

**Suggested caption:** Figure A1.9 – Notification interface of AudioMind.

FIGURE: A1.9 | images/screenshot_settings.png | Notification interface of AudioMind.

**Screen description.** The notification interface allows the user to review and configure the notification response. It shows the available channels (email, SMS, and voice), the current mode (simulation or live), the recipient configuration, and the notification status. It may allow the user to send a notification, retry a failed notification, or review the delivery result.

The interface should make the mode unmistakable. A simulation action should not look like a live emergency message. A live action should show the recipient and the channel before sending. The interface should also explain that the system does not contact public emergency services automatically.

The notification interface is connected to the user settings and the emergency event. The settings determine the mode and channels; the event records the outcome.

## A1.11 History Page

**Suggested caption:** Figure A1.10 – Analysis history page of AudioMind.

FIGURE: A1.10 | images/screenshot_history.png | Analysis history page of AudioMind.

**Screen description.** The history page lists previous analyses. Each entry may show the audio title or file name, the date, the risk severity, the emergency category, and the notification status. The user can open an entry to review the report, inspect the evidence, or export the result.

The history page is connected to the analysis results and emergency events. It should support a clear ordering, such as most recent first, and it should allow the user to distinguish between analyses with different severities. The page should respect user-level access so that a user sees only their own analyses.

The history page is important for audit and review. It allows a user to compare assessments, revisit an incident, and export a record. The project documentation does not describe pagination, search, or filtering, so the report does not claim those features.

## A1.12 Screenshot Capture Guidance

Screenshots have been captured from the running application using a consistent browser window size, the demo test account, and non-sensitive sample audio. Personal information, API keys, and real recipient details were not present in the demo data used for capture.

Captured screenshots have been inserted under their corresponding sections above, with the suggested captions applied and the image status lines updated accordingly. Sections without a dedicated capture remain marked as not available.

[[PAGEBREAK]]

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

[[PAGEBREAK]]

# REFERENCES

The following sources document the technologies, models, standards, and platform services referred to in this report. They were consulted for the technical descriptions and do not imply that every source was used directly in the AudioMind implementation. Web sources were accessed in November 2026.

[1] React Team, "React Documentation," Meta Open Source. [Online]. Available: https://react.dev/

[2] Vite, "Vite Documentation." [Online]. Available: https://vite.dev/

[3] S. Ramírez, "FastAPI Documentation." [Online]. Available: https://fastapi.tiangolo.com/

[4] Pydantic, "Pydantic Documentation." [Online]. Available: https://docs.pydantic.dev/

[5] SQLite, "SQLite Documentation." [Online]. Available: https://www.sqlite.org/docs.html

[6] aiosqlite, "aiosqlite: Asyncio interface to the SQLite database," GitHub. [Online]. Available: https://github.com/omnilib/aiosqlite

[7] Uvicorn, "Uvicorn Documentation." [Online]. Available: https://www.uvicorn.org/

[8] A. Radford, J. W. Kim, T. Xu, G. Brockman, C. McLeavey, and I. Sutskever, "Robust Speech Recognition via Large-Scale Weak Supervision," arXiv:2212.04356, Dec. 2022.

[9] OpenAI, "Whisper," GitHub. [Online]. Available: https://github.com/openai/whisper

[10] Y. Gong, Y.-A. Chung, and J. Glass, "AST: Audio Spectrogram Transformer," in Proc. Interspeech, 2021, pp. 571–575.

[11] J. F. Gemmeke et al., "Audio Set: An ontology and human-labeled dataset for audio events," in Proc. IEEE International Conference on Acoustics, Speech and Signal Processing (ICASSP), 2017, pp. 776–780.

[12] MIT Computer Science and Artificial Intelligence Laboratory, "ast-finetuned-audioset-10-10-0.4593," Hugging Face Model Card. [Online]. Available: https://huggingface.co/MIT/ast-finetuned-audioset-10-10-0.4593

[13] A. Défossez, "Hybrid Spectrogram and Waveform Source Separation," in Proc. International Society for Music Information Retrieval Conference (ISMIR), 2021.

[14] Facebook Research, "Demucs," GitHub. [Online]. Available: https://github.com/facebookresearch/demucs

[15] Google DeepMind, "Gemini 2.0 Flash," Gemini API Documentation. [Online]. Available: https://ai.google.dev/gemini-api/docs/models

[16] B. McFee et al., "librosa: Audio and Music Signal Analysis in Python," in Proc. 14th Python in Science Conference (SciPy), 2015, pp. 18–25.

[17] F. Pedregosa et al., "Scikit-learn: Machine Learning in Python," Journal of Machine Learning Research, vol. 12, pp. 2825–2830, 2011.

[18] C. R. Harris et al., "Array Programming with NumPy," Nature, vol. 585, pp. 357–362, 2020.

[19] P. Virtanen et al., "SciPy 1.0: Fundamental Algorithms for Scientific Computing in Python," Nature Methods, vol. 17, pp. 261–272, 2020.

[20] PySoundFile, "soundfile Documentation." [Online]. Available: https://python-soundfile.readthedocs.io/

[21] J. Robert, "pydub," GitHub. [Online]. Available: https://github.com/jiaaro/pydub

[22] FFmpeg, "FFmpeg Documentation." [Online]. Available: https://ffmpeg.org/documentation.html

[23] Twilio, "Programmable Messaging Documentation." [Online]. Available: https://www.twilio.com/docs/messaging

[24] Twilio, "Programmable Voice Documentation." [Online]. Available: https://www.twilio.com/docs/voice

[25] J. Klensin, "Simple Mail Transfer Protocol," RFC 5321, Internet Engineering Task Force, Oct. 2008.

[26] P. Resnick, Ed., "Internet Message Format," RFC 5322, Internet Engineering Task Force, Oct. 2008.

[27] OWASP Foundation, "Password Storage Cheat Sheet." [Online]. Available: https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html

[28] National Institute of Standards and Technology, "Digital Identity Guidelines: Authentication and Lifecycle Management," NIST Special Publication 800-63B, 2017.

[29] Render, "Render Documentation." [Online]. Available: https://render.com/docs

[30] MDN Web Docs, "MediaRecorder API." [Online]. Available: https://developer.mozilla.org/en-US/docs/Web/API/MediaRecorder

[31] World Wide Web Consortium, "MediaStream Recording," W3C Recommendation, 2021.

[32] MDN Web Docs, "Web Audio API." [Online]. Available: https://developer.mozilla.org/en-US/docs/Web/API/Web_Audio_API

[33] Hugging Face, "Transformers Documentation." [Online]. Available: https://huggingface.co/docs/transformers

[34] PyTorch, "PyTorch Documentation." [Online]. Available: https://pytorch.org/docs/

[35] FastAPI, "Security." [Online]. Available: https://fastapi.tiangolo.com/tutorial/security/

[36] SQLite, "Foreign Key Support." [Online]. Available: https://www.sqlite.org/foreignkeys.html

[37] Google, "Gemini API: Structured Output." [Online]. Available: https://ai.google.dev/gemini-api/docs/structured-output

[38] AssemblyAI, "Speech-to-Text API Documentation." [Online]. Available: https://www.assemblyai.com/docs

[39] OWASP Foundation, "Input Validation Cheat Sheet." [Online]. Available: https://cheatsheetseries.owasp.org/cheatsheets/Input_Validation_Cheat_Sheet.html

[40] Python Software Foundation, "hashlib — Secure hashes and message digests," Python 3 Documentation. [Online]. Available: https://docs.python.org/3/library/hashlib.html

[[PAGEBREAK]]
