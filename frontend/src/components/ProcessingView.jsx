import { useEffect, useMemo, useRef, useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  Circle,
  Clock,
  Cpu,
  LoaderCircle,
  ShieldAlert,
  X,
} from "lucide-react";
import { api } from "../api";
import { PIPELINE_STAGES, STAGE_INDEX } from "../stages";

export default function ProcessingView({ job, onComplete, onFailed, onCancel }) {
  const [current, setCurrent] = useState(job);
  const [error, setError] = useState("");
  const [elapsed, setElapsed] = useState(0);
  const startedRef = useRef(Date.now());
  const doneRef = useRef(false);

  useEffect(() => {
    const timer = setInterval(() => setElapsed(Math.floor((Date.now() - startedRef.current) / 1000)), 1000);
    return () => clearInterval(timer);
  }, []);

  useEffect(() => {
    let cancelled = false;
    let pollTimer = null;

    async function poll() {
      try {
        const data = await api.getJob(job.id);
        if (cancelled) return;
        setCurrent(data.job);
        if (data.job.status === "completed" && !doneRef.current) {
          doneRef.current = true;
          if (pollTimer) clearInterval(pollTimer);
          await onComplete(job.id);
          return;
        }
        if (data.job.status === "failed" && !doneRef.current) {
          doneRef.current = true;
          if (pollTimer) clearInterval(pollTimer);
          onFailed(data.job.error || "The analysis failed.");
        }
      } catch (err) {
        if (!cancelled) setError(err.message);
      }
    }

    poll();
    pollTimer = setInterval(poll, 1200);
    return () => {
      cancelled = true;
      if (pollTimer) clearInterval(pollTimer);
    };
  }, [job.id, onComplete, onFailed]);

  const currentIndex = useMemo(() => {
    if (current.status === "completed") return PIPELINE_STAGES.length;
    if (current.status === "failed") return STAGE_INDEX[current.stage] ?? 0;
    return STAGE_INDEX[current.stage] ?? 0;
  }, [current.stage, current.status]);

  const progress = current.status === "completed" ? 100 : current.progress || 0;

  return (
    <div className="processing-page">
      <header className="page-head">
        <div>
          <span className="eyebrow">
            <Cpu size={14} /> Job #{job.id}
          </span>
          <h1>Analysing your recording</h1>
          <p>
            The pipeline is running in the background. You can leave this view and
            return through History when it completes.
          </p>
        </div>
        <div className="head-status">
          <span className="status-pill amber">
            <LoaderCircle size={14} className="spin" /> {current.stage_label || "Working"}
          </span>
          <span className="status-pill">
            <Clock size={14} /> {Math.floor(elapsed / 60)}:{String(elapsed % 60).padStart(2, "0")}
          </span>
        </div>
      </header>

      <div className="processing-grid">
        <section className="card processing-card">
          <div className="processing-summary">
            <div className="progress-ring" style={{ "--progress": `${progress}%` }}>
              <div>
                <strong>{progress}%</strong>
                <span>complete</span>
              </div>
            </div>
            <div>
              <h2>{current.status === "failed" ? "Analysis failed" : "Nine-stage pipeline"}</h2>
              <p>
                {current.status === "failed"
                  ? current.error
                  : "Each stage records its engine and any fallback that was used. The final report keeps the evidence behind the risk assessment."}
              </p>
              <div className="progress-track">
                <span style={{ width: `${progress}%` }} />
              </div>
              {current.warnings?.length ? (
                <div className="inline-warning">
                  <AlertTriangle size={15} />
                  <span>{current.warnings.length} stage warning(s); see the final report.</span>
                </div>
              ) : null}
            </div>
          </div>

          <ol className="stage-list">
            {PIPELINE_STAGES.map((stage, index) => {
              const state =
                current.status === "failed" && index === currentIndex
                  ? "failed"
                  : index < currentIndex || current.status === "completed"
                    ? "done"
                    : index === currentIndex
                      ? "active"
                      : "pending";
              return (
                <li key={stage.id} className={state}>
                  <span className="stage-icon">
                    {state === "done" ? (
                      <CheckCircle2 size={18} />
                    ) : state === "active" ? (
                      <LoaderCircle size={18} className="spin" />
                    ) : state === "failed" ? (
                      <AlertTriangle size={18} />
                    ) : (
                      <Circle size={18} />
                    )}
                  </span>
                  <div>
                    <strong>{stage.label}</strong>
                    <small>
                      {state === "done"
                        ? "Complete"
                        : state === "active"
                          ? "Running…"
                          : state === "failed"
                            ? "Stopped"
                            : "Waiting"}
                    </small>
                  </div>
                </li>
              );
            })}
          </ol>
        </section>

        <aside className="card processing-side">
          <h2>While it runs</h2>
          <p>
            Deep learning inference and source separation can take time. The job is
            asynchronous, so the upload response returned immediately with a job id.
          </p>
          <div className="side-fact">
            <ShieldAlert size={17} />
            <div>
              <strong>Simulation-first alerts</strong>
              <span>Notifications are logged unless live mode and credentials are configured.</span>
            </div>
          </div>
          <div className="side-fact">
            <Cpu size={17} />
            <div>
              <strong>Engine transparency</strong>
              <span>The report states whether Whisper, AST, Demucs, Gemini, or a local fallback produced each result.</span>
            </div>
          </div>
          {error ? (
            <div className="form-alert" role="alert">
              <AlertTriangle size={16} /> {error}
            </div>
          ) : null}
          <button type="button" className="button button-ghost button-wide" onClick={onCancel}>
            <X size={16} /> Back to workspace
          </button>
          <p className="privacy-note">
            The job continues on the server even if you leave this screen.
          </p>
        </aside>
      </div>
    </div>
  );
}
