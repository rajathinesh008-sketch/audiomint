import { useEffect, useMemo, useRef, useState } from "react";
import { LoaderCircle, Pause, Play, TriangleAlert, Volume2 } from "lucide-react";
import { api } from "../api";
import { formatClock } from "../format";

const CATEGORY_COLORS = {
  emergency: "#fb7185",
  human: "#38bdf8",
  music: "#a78bfa",
  nature: "#34d399",
  ambient: "#94a3b8",
};

export default function Waveform({ audioId, duration = 0, events = [], showPlayer = true }) {
  const [envelope, setEnvelope] = useState([]);
  const [loading, setLoading] = useState(Boolean(audioId));
  const [error, setError] = useState("");
  const [playing, setPlaying] = useState(false);
  const [current, setCurrent] = useState(0);
  const audioRef = useRef(null);

  useEffect(() => {
    let cancelled = false;
    if (!audioId) {
      setLoading(false);
      return undefined;
    }
    setLoading(true);
    setError("");
    api
      .getWaveform(audioId)
      .then((data) => {
        if (!cancelled) setEnvelope(data.envelope || []);
      })
      .catch((err) => {
        if (!cancelled) setError(err.message);
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [audioId]);

  const total = Number(duration) || 0;
  const progress = total > 0 ? Math.min(1, current / total) : 0;

  const bars = useMemo(() => {
    if (!envelope.length) return [];
    return envelope.map((bucket) => {
      const amplitude = Math.max(Math.abs(bucket.min || 0), Math.abs(bucket.max || 0), bucket.rms || 0);
      return {
        amplitude: Math.max(0.02, Math.min(1, amplitude)),
        rms: Math.max(0.01, Math.min(1, bucket.rms || 0)),
      };
    });
  }, [envelope]);

  function togglePlayback() {
    const element = audioRef.current;
    if (!element) return;
    if (element.paused) {
      element.play().catch(() => setError("Playback was blocked by the browser."));
    } else {
      element.pause();
    }
  }

  function seek(event) {
    const element = audioRef.current;
    if (!element || !total) return;
    const rect = event.currentTarget.getBoundingClientRect();
    const ratio = Math.min(1, Math.max(0, (event.clientX - rect.left) / rect.width));
    element.currentTime = ratio * total;
    setCurrent(ratio * total);
  }

  return (
    <div className="waveform">
      {showPlayer ? (
        <div className="waveform-player">
          <button
            type="button"
            className="waveform-play"
            onClick={togglePlayback}
            disabled={!audioId || Boolean(error)}
            aria-label={playing ? "Pause audio" : "Play audio"}
          >
            {playing ? <Pause size={18} /> : <Play size={18} />}
          </button>
          <div className="waveform-time">
            <strong>{formatClock(current)}</strong>
            <span>/ {formatClock(total)}</span>
          </div>
          <span className="waveform-source">
            <Volume2 size={14} /> Original recording
          </span>
        </div>
      ) : null}

      <div
        className="waveform-canvas"
        onClick={seek}
        role="presentation"
        title="Click to seek"
      >
        {loading ? (
          <div className="waveform-empty">
            <LoaderCircle size={18} className="spin" /> Building waveform…
          </div>
        ) : error ? (
          <div className="waveform-empty muted">
            <TriangleAlert size={17} /> {error}
          </div>
        ) : bars.length ? (
          <div className="waveform-bars">
            {bars.map((bar, index) => (
              <span
                key={index}
                className={index / bars.length <= progress ? "played" : ""}
                style={{
                  height: `${Math.max(4, bar.amplitude * 100)}%`,
                  opacity: 0.42 + bar.rms * 0.9,
                }}
              />
            ))}
            <i className="waveform-cursor" style={{ left: `${progress * 100}%` }} />
          </div>
        ) : (
          <div className="waveform-empty muted">No waveform samples were returned.</div>
        )}

        {events.length > 0 && total > 0 ? (
          <div className="waveform-markers" aria-hidden="true">
            {events.slice(0, 80).map((event, index) => {
              const start = Math.max(0, Number(event.start) || 0);
              const end = Math.min(total, Number(event.end) || start + 0.4);
              const left = (start / total) * 100;
              const width = Math.max(0.35, ((end - start) / total) * 100);
              return (
                <span
                  key={`${event.label}-${index}`}
                  title={`${event.label} · ${start.toFixed(1)}s`}
                  style={{
                    left: `${left}%`,
                    width: `${width}%`,
                    background: CATEGORY_COLORS[event.category] || CATEGORY_COLORS.ambient,
                  }}
                />
              );
            })}
          </div>
        ) : null}
      </div>

      {audioId ? (
        <audio
          ref={audioRef}
          src={api.audioUrl(audioId)}
          preload="metadata"
          onPlay={() => setPlaying(true)}
          onPause={() => setPlaying(false)}
          onEnded={() => {
            setPlaying(false);
            setCurrent(0);
          }}
          onTimeUpdate={(event) => setCurrent(event.currentTarget.currentTime)}
          onError={() => setError("The audio preview could not be loaded for this session.")}
        >
          <track kind="captions" />
        </audio>
      ) : null}
    </div>
  );
}
