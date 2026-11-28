import { useMemo, useState } from "react";
import {
  AlertTriangle,
  BellRing,
  Check,
  CheckCircle2,
  LoaderCircle,
  Mail,
  MessageSquare,
  Phone,
  ShieldAlert,
  Siren,
  XCircle,
} from "lucide-react";
import { api } from "../api";
import { formatDate, severityClass } from "../format";

const CHANNELS = [
  { id: "email", label: "Email", icon: Mail },
  { id: "sms", label: "SMS", icon: MessageSquare },
  { id: "voice", label: "Voice call", icon: Phone },
];

const STATUS_ICONS = {
  simulated: CheckCircle2,
  sent: CheckCircle2,
  failed: XCircle,
  not_required: ShieldAlert,
  partial: AlertTriangle,
};

export default function EmergencyPanel({ report, notify }) {
  const initial = report.emergency || {};
  const risk = report.analysis?.risk || {};
  const [event, setEvent] = useState(initial);
  const [channels, setChannels] = useState(["email"]);
  const [mode, setMode] = useState(initial.notification_mode || "simulation");
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  const [ackBusy, setAckBusy] = useState(false);
  const [error, setError] = useState("");

  const score = Number(risk.score ?? event.score ?? 0);
  const severity = risk.severity || event.severity || "PEACEFUL";
  const category = risk.category || event.category || "General";
  const factors = risk.risk_factors || event.risk_factors || [];
  const evidence = risk.evidence || event.evidence || [];
  const signalScores = risk.signal_scores || {};
  const maxContribution = useMemo(
    () => Math.max(1, ...factors.map((factor) => Math.abs(Number(factor.contribution) || 0))),
    [factors],
  );

  function toggleChannel(id) {
    setChannels((current) =>
      current.includes(id) ? current.filter((item) => item !== id) : [...current, id],
    );
  }

  async function send() {
    if (!event.id) {
      setError("No emergency event is attached to this analysis.");
      return;
    }
    if (!channels.length) {
      setError("Select at least one notification channel.");
      return;
    }
    setBusy(true);
    setError("");
    try {
      const data = await api.sendNotification(event.id, {
        channels,
        mode,
        message: message.trim() || null,
      });
      setEvent(data.emergency);
      const status = data.notification?.status || "unknown";
      notify(
        status === "simulated"
          ? "Notification simulated and recorded in the event log."
          : `Notification dispatch finished with status: ${status}.`,
        status === "failed" ? "error" : "success",
      );
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function acknowledge() {
    if (!event.id || event.acknowledged) return;
    setAckBusy(true);
    setError("");
    try {
      const data = await api.acknowledge(event.id);
      setEvent(data.emergency);
      notify("Emergency event acknowledged.", "success");
    } catch (err) {
      setError(err.message);
    } finally {
      setAckBusy(false);
    }
  }

  const StatusIcon = STATUS_ICONS[event.notification_status] || ShieldAlert;

  return (
    <section className={`card emergency-panel ${severityClass(severity)}`}>
      <div className="emergency-head">
        <div className="score-ring" style={{ "--score": `${score}%` }}>
          <div>
            <strong>{score}</strong>
            <span>/ 100</span>
          </div>
        </div>
        <div className="emergency-title">
          <span className="eyebrow">
            <Siren size={14} /> Explainable risk assessment
          </span>
          <h2>
            {severity} <span className="severity-slash">/</span> {category}
          </h2>
          <p>{risk.reasoning || event.reasoning || "No risk reasoning was stored for this analysis."}</p>
          <div className="chip-row">
            <span className={`badge ${severityClass(severity)}`}>{severity}</span>
            <span className="badge">{category}</span>
            <span className="badge">
              <BellRing size={12} /> {event.notification_status || "not_required"}
            </span>
            {event.acknowledged ? (
              <span className="badge badge-green">
                <Check size={12} /> Acknowledged
              </span>
            ) : null}
          </div>
        </div>
        <div className="emergency-actions">
          <button
            type="button"
            className="button button-secondary"
            onClick={acknowledge}
            disabled={ackBusy || event.acknowledged || !event.id}
          >
            {ackBusy ? <LoaderCircle size={16} className="spin" /> : <CheckCircle2 size={16} />}
            {event.acknowledged ? "Acknowledged" : "Acknowledge"}
          </button>
        </div>
      </div>

      <div className="emergency-grid">
        <div className="risk-factors">
          <h3>Why this score</h3>
          {factors.length ? (
            <ul className="factor-list">
              {factors.map((factor, index) => {
                const contribution = Number(factor.contribution) || 0;
                const width = (Math.abs(contribution) / maxContribution) * 100;
                return (
                  <li key={`${factor.signal}-${factor.label}-${index}`}>
                    <div className="factor-head">
                      <span>
                        <strong>{factor.label}</strong>
                        <small>{factor.signal.replace(/_/g, " ")}</small>
                      </span>
                      <span className={contribution < 0 ? "negative" : ""}>
                        {contribution > 0 ? "+" : ""}
                        {contribution.toFixed(1)}
                      </span>
                    </div>
                    <div className="factor-track">
                      <span
                        className={contribution < 0 ? "negative" : ""}
                        style={{ width: `${Math.max(2, width)}%` }}
                      />
                    </div>
                    <p>{factor.detail}</p>
                  </li>
                );
              })}
            </ul>
          ) : (
            <p className="muted">No individual risk factors were stored.</p>
          )}
          <div className="signal-chips">
            {Object.entries(signalScores).map(([key, value]) => (
              <span key={key} className="signal-chip">
                <small>{key.replace(/_/g, " ")}</small>
                <strong>{Number(value).toFixed(1)}</strong>
              </span>
            ))}
          </div>
        </div>

        <div className="risk-evidence">
          <h3>Evidence trail</h3>
          {evidence.length ? (
            <ul className="evidence-list">
              {evidence.map((item, index) => (
                <li key={index}>{item}</li>
              ))}
            </ul>
          ) : (
            <p className="muted">No separate evidence entries were recorded.</p>
          )}

          <div className="recommended">
            <span>
              <ShieldAlert size={15} /> Recommended response
            </span>
            <p>{risk.recommended_response || event.recommended_response || "Review the report manually."}</p>
          </div>
          <p className="disclaimer">
            Decision support only. This score is not a confirmed emergency and must be verified by a
            human reviewer.
          </p>
        </div>

        <div className="notify-panel">
          <h3>Notification dispatch</h3>
          <div className="notify-status">
            <StatusIcon size={18} />
            <div>
              <strong>{event.notification_status || "not_required"}</strong>
              <span>
                {event.notification_mode || "simulation"} mode · updated{" "}
                {formatDate(event.updated_at)}
              </span>
            </div>
          </div>

          <div className="segmented segmented-small">
            {["simulation", "live"].map((option) => (
              <button
                type="button"
                key={option}
                className={mode === option ? "active" : ""}
                onClick={() => setMode(option)}
              >
                {option}
              </button>
            ))}
          </div>
          {mode === "live" ? (
            <p className="inline-warning">
              <AlertTriangle size={14} /> Live mode contacts the configured providers. Failures are
              recorded honestly and are not reported as delivered.
            </p>
          ) : null}

          <div className="channel-row">
            {CHANNELS.map((channel) => {
              const Icon = channel.icon;
              return (
                <button
                  type="button"
                  key={channel.id}
                  className={`channel-toggle ${channels.includes(channel.id) ? "active" : ""}`}
                  onClick={() => toggleChannel(channel.id)}
                >
                  <Icon size={15} /> {channel.label}
                </button>
              );
            })}
          </div>

          <label className="field">
            <span>Optional operator note</span>
            <textarea
              value={message}
              onChange={(event) => setMessage(event.target.value)}
              rows={3}
              maxLength={2000}
              placeholder="Added to the start of the notification body."
            />
          </label>

          {error ? (
            <div className="form-alert" role="alert">
              <AlertTriangle size={15} /> {error}
            </div>
          ) : null}

          <button type="button" className="button button-primary button-wide" onClick={send} disabled={busy}>
            {busy ? <LoaderCircle size={16} className="spin" /> : <BellRing size={16} />}
            {busy ? "Dispatching…" : "Send notification"}
          </button>

          {event.notification_log?.length ? (
            <ul className="notification-log">
              {event.notification_log.map((entry, index) => (
                <li key={index} className={entry.status}>
                  <span>{entry.channel}</span>
                  <strong>{entry.status}</strong>
                  <small>{entry.detail}</small>
                </li>
              ))}
            </ul>
          ) : (
            <p className="muted small">
              No dispatch attempts are recorded for this event. The pipeline only sends automatically
              at or above the configured severity threshold.
            </p>
          )}
        </div>
      </div>
    </section>
  );
}
