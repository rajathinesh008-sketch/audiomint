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
