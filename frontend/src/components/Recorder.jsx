import { useEffect, useRef, useState } from "react";
import {
  AlertTriangle,
  ArrowRight,
  Clock,
  Mic,
  Pause,
  Play,
  RotateCcw,
  Square,
  Trash2,
} from "lucide-react";

const MAX_SECONDS = 300;
const TARGET_RATE = 16000;

function formatTime(seconds) {
  const minutes = Math.floor(seconds / 60);
  const rest = Math.floor(seconds % 60);
  return `${String(minutes).padStart(2, "0")}:${String(rest).padStart(2, "0")}`;
}

function resample(samples, sourceRate, targetRate) {
  if (sourceRate === targetRate) return samples;
  const length = Math.max(1, Math.round((samples.length * targetRate) / sourceRate));
  const output = new Float32Array(length);
  const ratio = (samples.length - 1) / Math.max(1, length - 1);
  for (let index = 0; index < length; index += 1) {
    const position = index * ratio;
    const left = Math.floor(position);
    const right = Math.min(left + 1, samples.length - 1);
    const weight = position - left;
    output[index] = samples[left] * (1 - weight) + samples[right] * weight;
  }
  return output;
}

function encodeWav(samples, sampleRate) {
  const buffer = new ArrayBuffer(44 + samples.length * 2);
  const view = new DataView(buffer);
  const write = (offset, text) => {
    for (let index = 0; index < text.length; index += 1) {
      view.setUint8(offset + index, text.charCodeAt(index));
    }
  };
  write(0, "RIFF");
  view.setUint32(4, 36 + samples.length * 2, true);
  write(8, "WAVE");
  write(12, "fmt ");
  view.setUint32(16, 16, true);
  view.setUint16(20, 1, true);
  view.setUint16(22, 1, true);
  view.setUint32(24, sampleRate, true);
  view.setUint32(28, sampleRate * 2, true);
  view.setUint16(32, 2, true);
  view.setUint16(34, 16, true);
  write(36, "data");
  view.setUint32(40, samples.length * 2, true);
  let offset = 44;
  for (let index = 0; index < samples.length; index += 1) {
    const value = Math.max(-1, Math.min(1, samples[index]));
    view.setInt16(offset, value < 0 ? value * 0x8000 : value * 0x7fff, true);
    offset += 2;
  }
  return new Blob([view], { type: "audio/wav" });
}

export default function Recorder({ onAnalyze }) {
  const [state, setState] = useState("idle");
  const [elapsed, setElapsed] = useState(0);
  const [level, setLevel] = useState(0);
  const [file, setFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState("");
  const [title, setTitle] = useState("Microphone recording");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [paused, setPaused] = useState(false);

  const contextRef = useRef(null);
  const streamRef = useRef(null);
  const processorRef = useRef(null);
  const sourceRef = useRef(null);
  const gainRef = useRef(null);
  const chunksRef = useRef([]);
  const timerRef = useRef(null);
  const elapsedRef = useRef(0);
  const mountedRef = useRef(true);

  useEffect(() => {
    mountedRef.current = true;
    return () => {
      mountedRef.current = false;
      cleanup();
      if (previewUrl) URL.revokeObjectURL(previewUrl);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    if (!file) {
      setPreviewUrl("");
      return undefined;
    }
    const url = URL.createObjectURL(file);
    setPreviewUrl(url);
    return () => URL.revokeObjectURL(url);
  }, [file]);

  function cleanup() {
    if (timerRef.current) {
      clearInterval(timerRef.current);
      timerRef.current = null;
    }
    try {
      processorRef.current?.disconnect();
      sourceRef.current?.disconnect();
      gainRef.current?.disconnect();
    } catch {
      // Nodes may already be disconnected.
    }
    streamRef.current?.getTracks().forEach((track) => track.stop());
    if (contextRef.current && contextRef.current.state !== "closed") {
      contextRef.current.close().catch(() => {});
    }
    processorRef.current = null;
    sourceRef.current = null;
    gainRef.current = null;
    streamRef.current = null;
    contextRef.current = null;
  }

  async function start() {
    setError("");
    setFile(null);
    chunksRef.current = [];
    elapsedRef.current = 0;
    setElapsed(0);
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: {
          echoCancellation: true,
          noiseSuppression: true,
          autoGainControl: true,
          channelCount: 1,
        },
      });
      const AudioContext = window.AudioContext || window.webkitAudioContext;
      const context = new AudioContext();
      const source = context.createMediaStreamSource(stream);
      const processor = context.createScriptProcessor(4096, 1, 1);
      const gain = context.createGain();
      gain.gain.value = 0;
      processor.onaudioprocess = (event) => {
        const data = event.inputBuffer.getChannelData(0);
        chunksRef.current.push(new Float32Array(data));
        let sum = 0;
        for (let index = 0; index < data.length; index += 1) sum += data[index] * data[index];
        const rms = Math.sqrt(sum / data.length);
        if (mountedRef.current) setLevel(Math.min(1, rms * 6));
      };
      source.connect(processor);
      processor.connect(gain);
      gain.connect(context.destination);
      contextRef.current = context;
      streamRef.current = stream;
      processorRef.current = processor;
      sourceRef.current = source;
      gainRef.current = gain;
      setState("recording");
      setPaused(false);
      timerRef.current = setInterval(() => {
        elapsedRef.current += 1;
        if (mountedRef.current) setElapsed(elapsedRef.current);
        if (elapsedRef.current >= MAX_SECONDS) stop();
      }, 1000);
    } catch (err) {
      setError(
        err?.name === "NotAllowedError"
          ? "Microphone permission was denied. Allow access or use the upload tab instead."
          : `Could not start the microphone: ${err.message || err}`,
      );
      cleanup();
      setState("idle");
    }
  }

  async function stop() {
    if (!contextRef.current) return;
    const sampleRate = contextRef.current.sampleRate;
    const chunks = chunksRef.current;
    cleanup();
    setState("processing");
    setPaused(false);
    setLevel(0);
    try {
      const total = chunks.reduce((sum, chunk) => sum + chunk.length, 0);
      if (total < sampleRate * 0.4) {
        setError("The recording is too short. Record at least one second.");
        setState("idle");
        return;
      }
      const merged = new Float32Array(total);
      let offset = 0;
      chunks.forEach((chunk) => {
        merged.set(chunk, offset);
        offset += chunk.length;
      });
      const resampled = resample(merged, sampleRate, TARGET_RATE);
      const blob = encodeWav(resampled, TARGET_RATE);
      const nextFile = new File([blob], `recording-${Date.now()}.wav`, { type: "audio/wav" });
      setFile(nextFile);
      setState("stopped");
    } catch (err) {
      setError(`Could not prepare the recording: ${err.message || err}`);
      setState("idle");
    }
  }

  function togglePause() {
    if (!contextRef.current) return;
    if (paused) {
      contextRef.current.resume();
      setPaused(false);
    } else {
      contextRef.current.suspend();
      setPaused(true);
    }
  }

  function reset() {
    cleanup();
    setFile(null);
    setState("idle");
    setElapsed(0);
    elapsedRef.current = 0;
    setError("");
    setPaused(false);
    setLevel(0);
  }

  async function submit(event) {
    event.preventDefault();
    if (!file) return;
    setBusy(true);
    setError("");
    try {
      await onAnalyze(file, title.trim() || "Microphone recording", "recording");
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="recorder">
      <div className={`recorder-stage ${state}`}>
        <div className="recorder-orbit" aria-hidden="true">
          <span />
          <span />
          <span />
        </div>
        <div className="recorder-center">
          <Mic size={30} />
          <strong>
            {state === "recording" ? (paused ? "Paused" : "Recording") : state === "stopped" ? "Ready to submit" : "Microphone"}
          </strong>
          <span className="recorder-time">{formatTime(elapsed)}</span>
          <span className="recorder-hint">
            {state === "recording"
              ? paused
                ? "Resume when you are ready"
                : `Recording · ${MAX_SECONDS - elapsed}s remaining`
              : state === "stopped"
                ? "Listen to the preview, then run the analysis"
                : "Capture up to five minutes of audio"}
          </span>
        </div>
        <div className="level-meter" aria-hidden="true">
          {Array.from({ length: 28 }).map((_, index) => (
            <span
              key={index}
              style={{
                height: `${state === "recording" && !paused ? 10 + level * 70 * Math.abs(Math.sin(index * 0.8 + elapsed)) : 8}%`,
              }}
            />
          ))}
        </div>
      </div>

      <div className="recorder-controls">
        {state === "idle" ? (
          <button type="button" className="button button-primary" onClick={start}>
            <Mic size={17} /> Start recording
          </button>
        ) : null}
        {state === "recording" ? (
          <>
            <button type="button" className="button button-secondary" onClick={togglePause}>
              {paused ? <Play size={16} /> : <Pause size={16} />}
              {paused ? "Resume" : "Pause"}
            </button>
            <button type="button" className="button button-danger" onClick={stop}>
              <Square size={15} /> Stop & keep
            </button>
          </>
        ) : null}
        {state === "processing" ? <span className="muted">Preparing WAV…</span> : null}
        {state === "stopped" ? (
          <button type="button" className="button button-secondary" onClick={reset}>
            <RotateCcw size={16} /> Record again
          </button>
        ) : null}
      </div>

      {previewUrl ? (
        <div className="recorder-preview">
          <audio controls src={previewUrl}>
            <track kind="captions" />
          </audio>
          <span className="muted">
            <Clock size={14} /> {formatTime(elapsed)} · mono 16 kHz WAV
          </span>
        </div>
      ) : null}

      {state === "stopped" && file ? (
        <form className="upload-form recorder-form" onSubmit={submit}>
          <label className="field">
            <span>Report title</span>
            <div className="input-wrap">
              <Mic size={16} />
              <input
                value={title}
                onChange={(event) => setTitle(event.target.value)}
                maxLength={120}
              />
            </div>
          </label>
          {error ? (
            <div className="form-alert" role="alert">
              <AlertTriangle size={16} /> {error}
            </div>
          ) : null}
          <div className="button-row">
            <button type="button" className="button button-ghost" onClick={reset}>
              <Trash2 size={16} /> Discard
            </button>
            <button className="button button-primary" type="submit" disabled={busy}>
              {busy ? "Submitting…" : "Analyse recording"}
              <ArrowRight size={17} />
            </button>
          </div>
        </form>
      ) : null}

      {error && state !== "stopped" ? (
        <div className="form-alert" role="alert">
          <AlertTriangle size={16} /> {error}
        </div>
      ) : null}
    </div>
  );
}
