import { useMemo, useState } from "react";
import {
  Activity,
  AlertTriangle,
  ArrowLeft,
  AudioLines,
  BadgeCheck,
  CheckCircle2,
  Clock,
  Cpu,
  Download,
  FileAudio,
  FileJson,
  Gauge,
  Layers,
  ListMusic,
  MessageSquareText,
  Music2,
  Printer,
  Radio,
  ShieldAlert,
  Sparkles,
  Users,
  Waves,
} from "lucide-react";
import { api, downloadWithAuth } from "../api";
import { formatBytes, formatDate, formatDuration, formatPercent, titleCase } from "../format";
import Waveform from "./Waveform";
import Timeline from "./Timeline";
import EmergencyPanel from "./EmergencyPanel";

const PITCH_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"];

function Metric({ label, value, hint }) {
  return (
    <div className="metric">
      <span>{label}</span>
      <strong>{value}</strong>
      {hint ? <small>{hint}</small> : null}
    </div>
  );
}

function SectionHead({ icon: Icon, title, subtitle, extra }) {
  return (
    <div className="card-head">
      <div>
        <h2>
          <Icon size={17} /> {title}
        </h2>
        {subtitle ? <p>{subtitle}</p> : null}
      </div>
      {extra}
    </div>
  );
}

function speakerFor(segment, speakerSegments) {
  let best = null;
  let bestOverlap = 0;
  for (const candidate of speakerSegments) {
    const overlap =
      Math.min(Number(segment.end) || 0, Number(candidate.end) || 0) -
      Math.max(Number(segment.start) || 0, Number(candidate.start) || 0);
    if (overlap > bestOverlap) {
      bestOverlap = overlap;
      best = candidate;
    }
  }
  return best?.speaker || "Speaker —";
}

function Sparkline({ values = [], color = "var(--accent)" }) {
  const maximum = Math.max(0.0001, ...values.map((value) => Number(value) || 0));
  if (!values.length) return <span className="muted small">No energy profile.</span>;
  return (
    <div className="sparkline" aria-hidden="true">
      {values.map((value, index) => (
        <span
          key={index}
          style={{
            height: `${Math.max(4, ((Number(value) || 0) / maximum) * 100)}%`,
            background: color,
          }}
        />
      ))}
    </div>
  );
}

export default function ReportView({ report, onNew, notify }) {
  const analysis = report.analysis || {};
  const audio = report.audio || {};
  const job = report.job || {};
  const speakers = analysis.speakers || {};
  const soundEvents = analysis.sound_events || {};
  const music = analysis.music || {};
  const acoustic = analysis.acoustic || {};
  const sources = analysis.sources || {};
  const context = analysis.context || {};
  const [exporting, setExporting] = useState("");

  const duration = Number(audio.duration_seconds || acoustic.duration_seconds || 0);
  const speechSegments = analysis.speech_segments || [];
  const speakerSegments = speakers.segments || [];
  const eventItems = soundEvents.events || [];
  const warnings = analysis.warnings || job.warnings || [];
  const engines = analysis.engines || {};
  const chroma = music.chroma || [];
  const chromaMax = Math.max(0.0001, ...chroma.map((value) => Number(value) || 0));
  const topLabels = soundEvents.top_labels?.length
    ? soundEvents.top_labels
    : Object.values(
        eventItems.reduce((accumulator, event) => {
          if (!accumulator[event.label] || event.score > accumulator[event.label].score) {
            accumulator[event.label] = event;
          }
          return accumulator;
        }, {}),
      );

  const transcriptWords = useMemo(
    () => (analysis.transcript ? analysis.transcript.trim().split(/\s+/).length : 0),
    [analysis.transcript],
  );

  async function exportReport(format) {
    setExporting(format);
    try {
      await downloadWithAuth(api.exportUrl(job.id, format), `audiomind_${job.id}.${format}`);
      notify(`${format.toUpperCase()} export downloaded.`, "success");
    } catch (error) {
      notify(error.message, "error");
    } finally {
      setExporting("");
    }
  }

  return (
    <div className="report-page">
      <header className="report-head">
        <div>
          <span className="eyebrow">
            <BadgeCheck size={14} /> Analysis report · job #{job.id}
          </span>
          <h1>{audio.title || audio.filename || "Untitled recording"}</h1>
          <p className="report-meta">
            <span>
              <FileAudio size={14} /> {audio.filename}
            </span>
            <span>
              <Clock size={14} /> {formatDuration(duration)}
            </span>
            <span>
              <Waves size={14} /> {titleCase(audio.source)}
            </span>
            <span>{formatBytes(audio.size_bytes)}</span>
            <span>{formatDate(audio.created_at)}</span>
            <span>
              <Activity size={14} /> Language: {analysis.language || "unknown"}
            </span>
          </p>
        </div>
        <div className="report-actions">
          <button type="button" className="button button-ghost" onClick={onNew}>
            <ArrowLeft size={16} /> New analysis
          </button>
          <button type="button" className="button button-ghost" onClick={() => window.print()}>
            <Printer size={16} /> Print
          </button>
          <button
            type="button"
            className="button button-secondary"
            onClick={() => exportReport("json")}
            disabled={exporting === "json"}
          >
            <FileJson size={16} /> JSON
          </button>
          <button
            type="button"
            className="button button-primary"
            onClick={() => exportReport("csv")}
            disabled={exporting === "csv"}
          >
            <Download size={16} /> Export CSV
          </button>
        </div>
      </header>

      <EmergencyPanel report={report} notify={notify} />

      <div className="report-grid">
        <section className="card span-two recording-card">
          <SectionHead
            icon={Radio}
            title="Recording"
            subtitle="Waveform, separated event markers, and original audio."
            extra={
              <span className="status-pill">
                <AudioLines size={14} /> {Math.round(duration)}s · 16 kHz mono
              </span>
            }
          />
          <Waveform audioId={job.audio_id} duration={duration} events={eventItems} />
          <div className="recording-meta">
            <Metric label="Source" value={titleCase(audio.source)} />
            <Metric label="File size" value={formatBytes(audio.size_bytes)} />
            <Metric label="MIME type" value={audio.mime_type || "audio"} />
            <Metric label="Job created" value={formatDate(job.created_at, false)} />
          </div>
        </section>

        <section className="card span-two transcript-card">
          <SectionHead
            icon={MessageSquareText}
            title="Transcript"
            subtitle={`${transcriptWords} words · ${speechSegments.length} segment(s) · engine: ${
              engines.speech_recognition || "unknown"
            }`}
          />
          {analysis.transcript ? (
            <>
              <p className="transcript-body">{analysis.transcript}</p>
              {speechSegments.length ? (
                <div className="transcript-segments">
                  {speechSegments.map((segment, index) => (
                    <div className="transcript-line" key={index}>
                      <span className="transcript-time">
                        {Number(segment.start).toFixed(1)}–{Number(segment.end).toFixed(1)}s
                      </span>
                      <span className="transcript-speaker">{speakerFor(segment, speakerSegments)}</span>
                      <p>{segment.text}</p>
                    </div>
                  ))}
                </div>
              ) : null}
            </>
          ) : (
            <div className="empty-note">
              <MessageSquareText size={20} />
              <div>
                <strong>No speech was transcribed.</strong>
                <p>
                  The speech-recognition engine was <code>{engines.speech_recognition || "unavailable"}</code>.
                  Install faster-whisper or configure AssemblyAI to enable transcription. The pipeline
                  did not invent a transcript.
                </p>
              </div>
            </div>
          )}
        </section>

        <section className="card">
          <SectionHead
            icon={Users}
            title="Speakers"
            subtitle={`${speakers.count || 0} detected · ${speakers.method || "MFCC clustering"}`}
            extra={
              <span className="badge">
                <Gauge size={12} /> silhouette {Number(speakers.silhouette_score || 0).toFixed(2)}
              </span>
            }
          />
          <div className="metric-row">
            <Metric label="Speakers" value={speakers.count ?? 0} />
            <Metric label="Speech ratio" value={formatPercent(speakers.speech_ratio || 0, 0)} />
            <Metric label="Segments" value={speakerSegments.length} />
          </div>
          <Timeline
            items={speakerSegments.map((segment) => ({
              label: segment.speaker,
              start: segment.start,
              end: segment.end,
              category: "speaker",
              confidence: segment.confidence,
            }))}
            duration={duration}
            emptyLabel="No speech-like regions were detected for speaker analysis."
          />
        </section>

        <section className="card">
          <SectionHead
            icon={ListMusic}
            title="Sound events"
            subtitle={`${eventItems.length} window(s) · engine: ${engines.sound_events || "unknown"}`}
          />
          <div className="label-cloud">
            {topLabels.slice(0, 8).map((label) => (
              <div className={`label-chip category-${label.category || "ambient"}`} key={label.label}>
                <strong>{label.name || titleCase(label.label)}</strong>
                <span>{formatPercent(label.score || 0, 0)}</span>
              </div>
            ))}
            {!topLabels.length ? <p className="muted small">No sound labels passed the confidence floor.</p> : null}
          </div>
          <Timeline
            items={eventItems.map((event) => ({
              label: event.name || titleCase(event.label),
              start: event.start,
              end: event.end,
              category: event.category,
              score: event.score,
            }))}
            duration={duration}
            emptyLabel="No timed sound events were produced."
          />
        </section>

        <section className="card">
          <SectionHead
            icon={Music2}
            title="Music & tonality"
            subtitle={music.description || "No musical structure was detected."}
            extra={
              <span className={`badge ${music.is_music ? "badge-green" : ""}`}>
                {music.is_music ? "music detected" : "non-musical"}
              </span>
            }
          />
          <div className="metric-row">
            <Metric label="Tempo" value={`${Number(music.bpm || 0).toFixed(0)} BPM`} />
            <Metric label="Key" value={`${music.key || "—"} ${music.mode || ""}`} />
            <Metric label="Confidence" value={formatPercent(music.key_confidence || 0, 0)} />
          </div>
          <div className="chroma">
            {chroma.map((value, index) => (
              <div className="chroma-column" key={PITCH_NAMES[index]}>
                <span style={{ height: `${Math.max(3, ((Number(value) || 0) / chromaMax) * 100)}%` }} />
                <small>{PITCH_NAMES[index]}</small>
              </div>
            ))}
          </div>
          <div className="inline-facts">
            <span>Genre: {music.genre || "unknown"}</span>
            <span>Music score: {Number(music.music_score || 0).toFixed(2)}</span>
            <span>Engine: {engines.music_analysis || music.engine || "unknown"}</span>
          </div>
        </section>

        <section className="card">
          <SectionHead
            icon={Waves}
            title="Acoustic profile"
            subtitle={`${acoustic.sample_rate || 16000} Hz · ${acoustic.channels || 1} channel · ${acoustic.frame_count || 0} frames`}
          />
          <div className="metric-grid">
            <Metric label="RMS" value={Number(acoustic.rms || 0).toFixed(4)} />
            <Metric label="Peak" value={Number(acoustic.peak || 0).toFixed(4)} />
            <Metric label="Dynamic range" value={`${Number(acoustic.dynamic_range_db || 0).toFixed(1)} dB`} />
            <Metric label="Crest factor" value={Number(acoustic.crest_factor || 0).toFixed(2)} />
            <Metric label="Centroid" value={`${Math.round(Number(acoustic.spectral_centroid_hz || 0))} Hz`} />
            <Metric label="Rolloff" value={`${Math.round(Number(acoustic.spectral_rolloff_hz || 0))} Hz`} />
            <Metric label="Flatness" value={Number(acoustic.spectral_flatness || 0).toFixed(3)} />
            <Metric label="Harmonic ratio" value={Number(acoustic.harmonic_ratio || 0).toFixed(2)} />
            <Metric label="Est. F0" value={`${Math.round(Number(acoustic.estimated_f0_hz || 0))} Hz`} />
            <Metric label="Silence" value={formatPercent(acoustic.silence_ratio || 0, 0)} />
            <Metric label="Clipping" value={formatPercent(acoustic.clipping_ratio || 0, 2)} />
            <Metric label="Zero crossing" value={Number(acoustic.zero_crossing_rate || 0).toFixed(3)} />
          </div>
          <div className="energy-block">
            <span className="energy-label">Energy profile</span>
            <Sparkline values={acoustic.energy_profile || []} />
          </div>
          <div className="band-row">
            {Object.entries(acoustic.frequency_bands || {}).map(([band, value]) => (
              <div className="band" key={band}>
                <span>{band.replace("_ratio", "")}</span>
                <div className="band-track">
                  <i style={{ width: `${Math.min(100, (Number(value) || 0) * 100)}%` }} />
                </div>
                <strong>{formatPercent(value || 0, 0)}</strong>
              </div>
            ))}
          </div>
        </section>

        <section className="card">
          <SectionHead
            icon={Layers}
            title="Separated sources"
            subtitle={`${sources.mode || "none"} · engine: ${engines.source_separation || sources.engine || "unknown"}`}
          />
          {sources.note ? <p className="card-note">{sources.note}</p> : null}
          {sources.stems?.length ? (
            <div className="stem-list">
              {sources.stems.map((stem) => (
                <div className="stem" key={stem.name}>
                  <div className="stem-head">
                    <span>
                      <Music2 size={15} /> {titleCase(stem.name)}
                    </span>
                    <small>
                      {formatDuration(stem.duration_seconds)} · {formatBytes(stem.size_bytes)}
                    </small>
                  </div>
                  <audio controls preload="none" src={stem.url}>
                    <track kind="captions" />
                  </audio>
                </div>
              ))}
            </div>
          ) : (
            <div className="empty-note compact">
              <Layers size={18} />
              <p>No stems were produced for this analysis.</p>
            </div>
          )}
        </section>

        <section className="card span-two context-card">
          <SectionHead
            icon={Sparkles}
            title="Contextual interpretation"
            subtitle={`Engine: ${engines.context || context.engine || "unknown"} · level: ${
              context.emergency_assessment?.level || "none"
            }`}
            extra={
              <span className={`badge level-${context.emergency_assessment?.level || "none"}`}>
                <ShieldAlert size={12} /> {context.emergency_assessment?.level || "none"}
              </span>
            }
          />
          <div className="context-grid">
            <div>
              <h3>Scene</h3>
              <p>{context.scene_description || "No scene description was produced."}</p>
            </div>
            <div>
              <h3>Sound interpretation</h3>
              <p>{context.sound_interpretation || "No sound interpretation was produced."}</p>
            </div>
            <div className="context-summary">
              <h3>Summary</h3>
              <p>{context.summary || "No summary was produced."}</p>
            </div>
          </div>
          {context.notable_observations?.length ? (
            <ul className="observation-list">
              {context.notable_observations.map((item, index) => (
                <li key={index}>
                  <CheckCircle2 size={14} /> {item}
                </li>
              ))}
            </ul>
          ) : null}
        </section>

        <section className="card span-two engines-card">
          <SectionHead
            icon={Cpu}
            title="Engine transparency & warnings"
            subtitle="Every stage records which implementation actually ran."
          />
          <div className="engine-grid">
            {Object.entries(engines).map(([stage, engine]) => (
              <div className="engine-row" key={stage}>
                <span>{titleCase(stage)}</span>
                <code>{engine}</code>
              </div>
            ))}
            {!Object.keys(engines).length ? <p className="muted small">No engine metadata was stored.</p> : null}
          </div>
          {warnings.length ? (
            <ul className="warning-list">
              {warnings.map((warning, index) => (
                <li key={index}>
                  <AlertTriangle size={15} />
                  <span>{warning}</span>
                </li>
              ))}
            </ul>
          ) : (
            <p className="muted small">
              <CheckCircle2 size={14} /> No stage warnings were recorded.
            </p>
          )}
          <p className="disclaimer">
            <ShieldAlert size={14} /> AudioMind is a decision-support prototype. It is not a certified
            emergency service, and the absence of a warning does not guarantee that no emergency is
            present.
          </p>
        </section>
      </div>
    </div>
  );
}
