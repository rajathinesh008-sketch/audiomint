import { useMemo, useState } from "react";
import {
  ArrowRight,
  CheckCircle2,
  Clock,
  FileAudio,
  History,
  LoaderCircle,
  RefreshCw,
  Search,
  ShieldAlert,
  Trash2,
  TriangleAlert,
} from "lucide-react";
import { formatDate, formatDuration, severityClass } from "../format";

const FILTERS = ["all", "completed", "processing", "failed"];

export default function HistoryView({ items = [], onOpen, onDelete, onRefresh }) {
  const [filter, setFilter] = useState("all");
  const [query, setQuery] = useState("");
  const [confirmId, setConfirmId] = useState(null);
  const [deleting, setDeleting] = useState(null);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState("");

  const stats = useMemo(
    () => ({
      total: items.length,
      completed: items.filter((item) => item.status === "completed").length,
      alerts: items.filter((item) => ["WARNING", "CRITICAL"].includes(item.severity)).length,
      active: items.filter((item) => ["queued", "processing"].includes(item.status)).length,
    }),
    [items],
  );

  const visible = useMemo(() => {
    const needle = query.trim().toLowerCase();
    return items.filter((item) => {
      if (filter === "processing" && !["queued", "processing"].includes(item.status)) return false;
      if (filter === "completed" && item.status !== "completed") return false;
      if (filter === "failed" && item.status !== "failed") return false;
      if (!needle) return true;
      return [item.title, item.filename, item.category, item.severity]
        .filter(Boolean)
        .some((value) => String(value).toLowerCase().includes(needle));
    });
  }, [filter, items, query]);

  async function refresh() {
    setRefreshing(true);
    setError("");
    try {
      await onRefresh();
    } catch (err) {
      setError(err.message);
    } finally {
      setRefreshing(false);
    }
  }

  async function remove(jobId) {
    setDeleting(jobId);
    setError("");
    try {
      await onDelete(jobId);
      setConfirmId(null);
    } catch (err) {
      setError(err.message);
    } finally {
      setDeleting(null);
    }
  }

  return (
    <div className="history-page">
      <header className="page-head">
        <div>
          <span className="eyebrow">
            <History size={14} /> Analysis archive
          </span>
          <h1>History</h1>
          <p>
            Every completed, running, and failed job for your account. Reports keep the
            evidence and engine provenance from the original run.
          </p>
        </div>
        <div className="head-status">
          <button type="button" className="button button-secondary" onClick={refresh} disabled={refreshing}>
            {refreshing ? <LoaderCircle size={16} className="spin" /> : <RefreshCw size={16} />}
            Refresh
          </button>
        </div>
      </header>

      <div className="stat-row">
        <div className="stat-card">
          <span>Total jobs</span>
          <strong>{stats.total}</strong>
          <small>across this account</small>
        </div>
        <div className="stat-card">
          <span>Completed</span>
          <strong>{stats.completed}</strong>
          <small>reports available</small>
        </div>
        <div className="stat-card">
          <span>Active</span>
          <strong>{stats.active}</strong>
          <small>queued or processing</small>
        </div>
        <div className="stat-card stat-alert">
          <span>Warnings</span>
          <strong>{stats.alerts}</strong>
          <small>WARNING or CRITICAL</small>
        </div>
      </div>

      <section className="card history-card">
        <div className="history-toolbar">
          <div className="segmented">
            {FILTERS.map((option) => (
              <button
                type="button"
                key={option}
                className={filter === option ? "active" : ""}
                onClick={() => setFilter(option)}
              >
                {option}
              </button>
            ))}
          </div>
          <label className="search-box">
            <Search size={16} />
            <input
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder="Search title, file, category…"
            />
          </label>
        </div>

        {error ? (
          <div className="form-alert" role="alert">
            <TriangleAlert size={16} /> {error}
          </div>
        ) : null}

        {visible.length ? (
          <div className="history-list">
            {visible.map((item) => (
              <article className="history-item" key={item.job_id}>
                <div className={`history-mark ${severityClass(item.severity)}`}>
                  {item.status === "completed" ? (
                    <ShieldAlert size={20} />
                  ) : item.status === "failed" ? (
                    <TriangleAlert size={20} />
                  ) : (
                    <LoaderCircle size={20} className="spin" />
                  )}
                </div>
                <div className="history-main">
                  <div className="history-title">
                    <h3>{item.title || item.filename || `Job #${item.job_id}`}</h3>
                    <span className={`badge ${severityClass(item.severity)}`}>
                      {item.severity || item.status}
                    </span>
                    {item.risk_score !== null && item.risk_score !== undefined ? (
                      <span className="badge">score {item.risk_score}</span>
                    ) : null}
                    {item.category ? <span className="badge">{item.category}</span> : null}
                  </div>
                  <p className="history-meta">
                    <span>
                      <FileAudio size={13} /> {item.filename}
                    </span>
                    <span>
                      <Clock size={13} /> {formatDuration(item.duration_seconds)}
                    </span>
                    <span>{formatDate(item.created_at)}</span>
                    <span>job #{item.job_id}</span>
                    <span>
                      <CheckCircle2 size={13} /> {item.notification_status || "no notification"}
                    </span>
                  </p>
                </div>
                <div className="history-actions">
                  <button
                    type="button"
                    className="button button-secondary"
                    onClick={() => onOpen(item.job_id)}
                    disabled={!item.result_id}
                  >
                    Open report <ArrowRight size={15} />
                  </button>
                  {confirmId === item.job_id ? (
                    <div className="confirm-row">
                      <button
                        type="button"
                        className="button button-danger button-small"
                        onClick={() => remove(item.job_id)}
                        disabled={deleting === item.job_id}
                      >
                        {deleting === item.job_id ? "Deleting…" : "Confirm delete"}
                      </button>
                      <button
                        type="button"
                        className="button button-ghost button-small"
                        onClick={() => setConfirmId(null)}
                      >
                        Cancel
                      </button>
                    </div>
                  ) : (
                    <button
                      type="button"
                      className="icon-button danger"
                      onClick={() => setConfirmId(item.job_id)}
                      aria-label="Delete analysis"
                    >
                      <Trash2 size={16} />
                    </button>
                  )}
                </div>
              </article>
            ))}
          </div>
        ) : (
          <div className="empty-state">
            <History size={26} />
            <strong>{items.length ? "No jobs match this filter." : "No analyses yet."}</strong>
            <p>
              {items.length
                ? "Change the filter or clear the search to see the rest of the archive."
                : "Run your first recording from the workspace and it will appear here."}
            </p>
          </div>
        )}
      </section>
    </div>
  );
}
