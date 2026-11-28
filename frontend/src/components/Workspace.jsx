import { useEffect, useRef, useState } from "react";
import {
  AlertTriangle,
  ArrowRight,
  AudioLines,
  CheckCircle2,
  FileAudio,
  Gauge,
  Mic,
  ShieldAlert,
  Sparkles,
  UploadCloud,
  X,
} from "lucide-react";
import Recorder from "./Recorder";
import { PIPELINE_STAGES } from "../stages";

const STAGES = PIPELINE_STAGES.map((stage) => stage.label);

const ACCEPT = ".wav,.mp3,.m4a,.aac,.ogg,.flac,.webm,.mp4";

function formatBytes(value) {
  if (!value) return "0 B";
  const units = ["B", "KB", "MB", "GB"];
  const index = Math.min(units.length - 1, Math.floor(Math.log(value) / Math.log(1024)));
  return `${(value / 1024 ** index).toFixed(index === 0 ? 0 : 1)} ${units[index]}`;
}

export default function Workspace({ onAnalyze, health, error }) {
  const [tab, setTab] = useState("upload");
  const [file, setFile] = useState(null);
  const [title, setTitle] = useState("");
  const [dragging, setDragging] = useState(false);
  const [busy, setBusy] = useState(false);
  const [localError, setLocalError] = useState("");
  const [previewUrl, setPreviewUrl] = useState("");
  const inputRef = useRef(null);

  useEffect(() => {
    if (!file) {
      setPreviewUrl("");
      return undefined;
    }
    const url = URL.createObjectURL(file);
    setPreviewUrl(url);
    return () => URL.revokeObjectURL(url);
  }, [file]);

  function chooseFile(nextFile) {
    setLocalError("");
    if (!nextFile) return;
    if (nextFile.size > 100 * 1024 * 1024) {
      setLocalError("The file is larger than the 100 MB upload limit.");
      return;
    }
    setFile(nextFile);
    if (!title) setTitle(nextFile.name.replace(/\.[^.]+$/, ""));
  }

  async function submit(event) {
    event.preventDefault();
    if (!file) {
      setLocalError("Choose an audio file first.");
      return;
    }
    setBusy(true);
    setLocalError("");
    try {
      await onAnalyze(file, title.trim() || file.name, "upload");
    } catch (err) {
      setLocalError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="workspace-page">
      <header className="page-head">
        <div>
          <span className="eyebrow">
            <Sparkles size={14} /> Audio intelligence
          </span>
          <h1>Analyse a recording</h1>
          <p>
            Turn one recording into a structured report: transcript, speakers, sound
            events, music, separated sources, contextual interpretation, and an
            explainable risk assessment.
          </p>
        </div>
        <div className="head-status">
          <span className={`status-pill ${health?.ai_mode === "heuristic" ? "amber" : "green"}`}>
            <Gauge size={14} />
            AI mode: {health?.ai_mode || "auto"}
          </span>
          <span className="status-pill">
            <ShieldAlert size={14} />
            Alerts: {health?.notification_mode || "simulation"}
          </span>
        </div>
      </header>

      <div className="workspace-grid">
        <section className="card input-card">
          <div className="card-head">
            <div>
              <h2>Audio input</h2>
              <p>Upload an existing file or capture a new recording.</p>
            </div>
            <div className="segmented" role="tablist">
              <button
                type="button"
                className={tab === "upload" ? "active" : ""}
                onClick={() => setTab("upload")}
              >
                <UploadCloud size={15} /> Upload
              </button>
              <button
                type="button"
                className={tab === "record" ? "active" : ""}
                onClick={() => setTab("record")}
              >
                <Mic size={15} /> Record
              </button>
            </div>
          </div>

          {tab === "upload" ? (
            <form onSubmit={submit} className="upload-form">
              <div
                className={`dropzone ${dragging ? "dragging" : ""} ${file ? "has-file" : ""}`}
                onDragOver={(event) => {
                  event.preventDefault();
                  setDragging(true);
                }}
                onDragLeave={() => setDragging(false)}
                onDrop={(event) => {
                  event.preventDefault();
                  setDragging(false);
                  chooseFile(event.dataTransfer.files?.[0]);
                }}
                onClick={() => inputRef.current?.click()}
                role="button"
                tabIndex={0}
                onKeyDown={(event) => {
                  if (event.key === "Enter" || event.key === " ") inputRef.current?.click();
                }}
              >
                <input
                  ref={inputRef}
                  type="file"
                  accept={ACCEPT}
                  hidden
                  onChange={(event) => chooseFile(event.target.files?.[0])}
                />
                {file ? (
                  <>
                    <span className="drop-icon success">
                      <FileAudio size={28} />
                    </span>
                    <strong>{file.name}</strong>
                    <span className="muted">
                      {formatBytes(file.size)} · {file.type || "audio file"}
                    </span>
                    <button
                      type="button"
                      className="link-button"
                      onClick={(event) => {
                        event.stopPropagation();
                        setFile(null);
                      }}
                    >
                      <X size={14} /> Remove
                    </button>
                  </>
                ) : (
                  <>
                    <span className="drop-icon">
                      <UploadCloud size={28} />
                    </span>
                    <strong>Drop an audio file here</strong>
                    <span className="muted">or click to browse · WAV, MP3, M4A, OGG, FLAC</span>
                    <span className="drop-limit">Maximum 100 MB</span>
                  </>
                )}
              </div>

              {file && previewUrl ? (
                <audio className="inline-audio" controls src={previewUrl}>
                  <track kind="captions" />
                </audio>
              ) : null}

              <label className="field">
                <span>Report title</span>
                <div className="input-wrap">
                  <AudioLines size={16} />
                  <input
                    value={title}
                    onChange={(event) => setTitle(event.target.value)}
                    placeholder="e.g. Apartment hallway recording"
                    maxLength={120}
                  />
                </div>
              </label>

              {localError || error ? (
                <div className="form-alert" role="alert">
                  <AlertTriangle size={16} /> {localError || error}
                </div>
              ) : null}

              <button className="button button-primary button-wide" type="submit" disabled={busy}>
                {busy ? "Submitting…" : "Run nine-stage analysis"}
                <ArrowRight size={17} />
              </button>
              <p className="privacy-note">
                The recording is stored on the AudioMind backend and linked only to your
                account. Analysis is decision support, not a certified emergency service.
              </p>
            </form>
          ) : (
            <Recorder onAnalyze={onAnalyze} />
          )}
        </section>

        <aside className="card pipeline-card">
          <div className="card-head">
            <div>
              <h2>What happens next</h2>
              <p>The job runs asynchronously and reports progress at each hand-off.</p>
            </div>
          </div>
          <ol className="pipeline-list">
            {STAGES.map((stage, index) => (
              <li key={stage}>
                <span className="pipeline-index">{String(index + 1).padStart(2, "0")}</span>
                <span>{stage}</span>
                {index < 3 ? <CheckCircle2 size={15} className="pipeline-check" /> : null}
              </li>
            ))}
          </ol>
          <div className="pipeline-note">
            <ShieldAlert size={16} />
            <p>
              Emergency labels are evidence, not a confirmed incident. The report shows
              the factors and reasoning behind every severity level.
            </p>
          </div>
        </aside>
      </div>
    </div>
  );
}
