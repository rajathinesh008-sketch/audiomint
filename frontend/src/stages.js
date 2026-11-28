export const PIPELINE_STAGES = [
  { id: "preprocessing", label: "Preprocessing & acoustic analysis", short: "Preprocessing" },
  { id: "speech_recognition", label: "Whisper speech recognition", short: "Speech" },
  { id: "speaker_analysis", label: "MFCC speaker analysis", short: "Speakers" },
  { id: "sound_events", label: "AST sound event classification", short: "Sound events" },
  { id: "music_analysis", label: "Music & tonal analysis", short: "Music" },
  { id: "source_separation", label: "Demucs source separation", short: "Sources" },
  { id: "context", label: "Gemini contextual understanding", short: "Context" },
  { id: "risk_assessment", label: "Explainable risk assessment", short: "Risk" },
  { id: "notification", label: "Notification dispatch", short: "Notification" },
];

export const STAGE_INDEX = Object.fromEntries(
  PIPELINE_STAGES.map((stage, index) => [stage.id, index]),
);
