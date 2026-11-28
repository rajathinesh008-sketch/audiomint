import { useEffect, useMemo, useState } from "react";
import {
  AlertTriangle,
  BellRing,
  CheckCircle2,
  Info,
  KeyRound,
  LoaderCircle,
  Lock,
  Mail,
  MessageSquare,
  Phone,
  Save,
  ShieldCheck,
  Smartphone,
  UserRound,
} from "lucide-react";
import { api } from "../api";
import { formatDate } from "../format";

const SEVERITIES = ["INFO", "WARNING", "CRITICAL", "NEVER"];
const CHANNELS = [
  { id: "email", label: "Email", icon: Mail, field: "email_recipient", enabled: "email_enabled" },
  { id: "sms", label: "SMS", icon: MessageSquare, field: "sms_recipient", enabled: "sms_enabled" },
  { id: "voice", label: "Voice call", icon: Phone, field: "voice_recipient", enabled: "voice_enabled" },
];

const DEFAULT_SETTINGS = {
  notification_mode: "simulation",
  email_enabled: true,
  sms_enabled: false,
  voice_enabled: false,
  email_recipient: "",
  sms_recipient: "",
  voice_recipient: "",
  auto_notify_severity: "WARNING",
  theme: "dark",
};

export default function SettingsView({ settings, user, onRefresh, onUserUpdate, notify }) {
  const [profile, setProfile] = useState({
    full_name: user?.full_name || "",
    email: user?.email || "",
    phone: user?.phone || "",
  });
  const [passwords, setPasswords] = useState({ current: "", next: "", confirm: "" });
  const [prefs, setPrefs] = useState({ ...DEFAULT_SETTINGS, ...(settings || {}) });
  const [testChannels, setTestChannels] = useState(["email"]);
  const [testMode, setTestMode] = useState(settings?.notification_mode || "simulation");
  const [testResult, setTestResult] = useState(null);
  const [busy, setBusy] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    if (settings) setPrefs({ ...DEFAULT_SETTINGS, ...settings });
    if (settings?.notification_mode) setTestMode(settings.notification_mode);
  }, [settings]);

  useEffect(() => {
    if (!user) return;
    setProfile({
      full_name: user.full_name || "",
      email: user.email || "",
      phone: user.phone || "",
    });
  }, [user]);

  const initials = useMemo(
    () =>
      (profile.full_name || user?.username || "A")
        .split(" ")
        .map((part) => part[0])
        .join("")
        .slice(0, 2)
        .toUpperCase(),
    [profile.full_name, user?.username],
  );

  function updateProfile(key) {
    return (event) => setProfile((current) => ({ ...current, [key]: event.target.value }));
  }

  function updatePassword(key) {
    return (event) => setPasswords((current) => ({ ...current, [key]: event.target.value }));
  }

  function updatePref(key) {
    return (event) => setPrefs((current) => ({ ...current, [key]: event.target.value }));
  }

  function togglePrefChannel(channel) {
    setPrefs((current) => {
      const enabled = !current[channel.enabled];
      const next = { ...current, [channel.enabled]: enabled };
      if (enabled && !current[channel.field] && channel.id === "email" && user?.email) {
        next[channel.field] = user.email;
      }
      return next;
    });
  }

  async function saveProfile(event) {
    event.preventDefault();
    setBusy("profile");
    setError("");
    try {
      const data = await api.updateProfile(profile);
      onUserUpdate(data.user);
      notify("Profile updated.", "success");
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy("");
    }
  }

  async function savePassword(event) {
    event.preventDefault();
    setError("");
    if (passwords.next !== passwords.confirm) {
      setError("The new password and confirmation do not match.");
      return;
    }
    setBusy("password");
    try {
      await api.changePassword({
        current_password: passwords.current,
        new_password: passwords.next,
      });
      setPasswords({ current: "", next: "", confirm: "" });
      notify("Password changed. Other sessions were revoked.", "success");
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy("");
    }
  }

  async function savePreferences(event) {
    event.preventDefault();
    setBusy("preferences");
    setError("");
    try {
      const data = await api.updateSettings(prefs);
      setPrefs({ ...DEFAULT_SETTINGS, ...data.settings });
      if (onRefresh) await onRefresh();
      notify("Notification preferences saved.", "success");
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy("");
    }
  }

  async function sendTest() {
    if (!testChannels.length) {
      setError("Select at least one channel for the test.");
      return;
    }
    setBusy("test");
    setError("");
    try {
      const data = await api.testNotification({ channels: testChannels, mode: testMode });
      setTestResult(data.notification);
      notify(`Test dispatch finished: ${data.notification?.status || "unknown"}.`, "info");
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy("");
    }
  }

  return (
    <div className="settings-page">
      <header className="page-head">
        <div>
          <span className="eyebrow">
            <ShieldCheck size={14} /> Account & alerting
          </span>
          <h1>Settings</h1>
          <p>
            Manage your profile, password, and the notification path used when an analysis
            crosses your chosen severity threshold.
          </p>
        </div>
        <div className="head-status">
          <span className="status-pill">
            <Lock size={14} /> PBKDF2 sessions
          </span>
        </div>
      </header>

      {error ? (
        <div className="form-alert" role="alert">
          <AlertTriangle size={16} /> {error}
        </div>
      ) : null}

      <div className="settings-grid">
        <section className="card profile-card">
          <div className="card-head">
            <div>
              <h2>
                <UserRound size={17} /> Profile
              </h2>
              <p>Your account identity and contact details.</p>
            </div>
            <span className="avatar large">{initials}</span>
          </div>
          <form className="settings-form" onSubmit={saveProfile}>
            <label className="field">
              <span>Username</span>
              <div className="input-wrap">
                <UserRound size={16} />
                <input value={user?.username || ""} disabled />
              </div>
            </label>
            <label className="field">
              <span>Full name</span>
              <div className="input-wrap">
                <UserRound size={16} />
                <input
                  value={profile.full_name}
                  onChange={updateProfile("full_name")}
                  maxLength={120}
                  placeholder="Your name"
                />
              </div>
            </label>
            <label className="field">
              <span>Email</span>
              <div className="input-wrap">
                <Mail size={16} />
                <input
                  type="email"
                  value={profile.email}
                  onChange={updateProfile("email")}
                  required
                />
              </div>
            </label>
            <label className="field">
              <span>Phone</span>
              <div className="input-wrap">
                <Phone size={16} />
                <input
                  value={profile.phone}
                  onChange={updateProfile("phone")}
                  maxLength={40}
                  placeholder="Optional"
                />
              </div>
            </label>
            <div className="settings-foot">
              <small>Account created {formatDate(user?.created_at, false)}</small>
              <button type="submit" className="button button-primary" disabled={busy === "profile"}>
                {busy === "profile" ? <LoaderCircle size={16} className="spin" /> : <Save size={16} />}
                Save profile
              </button>
            </div>
          </form>
        </section>

        <section className="card">
          <div className="card-head">
            <div>
              <h2>
                <KeyRound size={17} /> Password
              </h2>
              <p>Changing the password revokes your other active sessions.</p>
            </div>
          </div>
          <form className="settings-form" onSubmit={savePassword}>
            <label className="field">
              <span>Current password</span>
              <div className="input-wrap">
                <Lock size={16} />
                <input
                  type="password"
                  value={passwords.current}
                  onChange={updatePassword("current")}
                  autoComplete="current-password"
                  required
                />
              </div>
            </label>
            <label className="field">
              <span>New password</span>
              <div className="input-wrap">
                <Lock size={16} />
                <input
                  type="password"
                  value={passwords.next}
                  onChange={updatePassword("next")}
                  autoComplete="new-password"
                  minLength={8}
                  required
                />
              </div>
              <small className="field-note">At least 8 characters with a digit.</small>
            </label>
            <label className="field">
              <span>Confirm new password</span>
              <div className="input-wrap">
                <Lock size={16} />
                <input
                  type="password"
                  value={passwords.confirm}
                  onChange={updatePassword("confirm")}
                  autoComplete="new-password"
                  minLength={8}
                  required
                />
              </div>
            </label>
            <div className="settings-foot">
              <small>Sessions expire after 24 hours.</small>
              <button type="submit" className="button button-secondary" disabled={busy === "password"}>
                {busy === "password" ? <LoaderCircle size={16} className="spin" /> : <KeyRound size={16} />}
                Update password
              </button>
            </div>
          </form>
        </section>

        <section className="card span-two notification-settings">
          <div className="card-head">
            <div>
              <h2>
                <BellRing size={17} /> Notifications
              </h2>
              <p>
                Simulation mode records every dispatch attempt without contacting a provider.
                Live mode requires SMTP or Twilio credentials on the server.
              </p>
            </div>
            <span className={`badge ${prefs.notification_mode === "live" ? "badge-amber" : "badge-green"}`}>
              {prefs.notification_mode}
            </span>
          </div>

          <form className="settings-form" onSubmit={savePreferences}>
            <div className="settings-columns">
              <div>
                <span className="field-label">Dispatch mode</span>
                <div className="segmented">
                  {["simulation", "live"].map((option) => (
                    <button
                      type="button"
                      key={option}
                      className={prefs.notification_mode === option ? "active" : ""}
                      onClick={() => setPrefs((current) => ({ ...current, notification_mode: option }))}
                    >
                      {option}
                    </button>
                  ))}
                </div>
                <p className="field-note">
                  {prefs.notification_mode === "live"
                    ? "Live mode will attempt real delivery. Failures are recorded honestly."
                    : "Simulation mode is safe for demonstrations and never sends a message."}
                </p>

                <label className="field">
                  <span>Automatic notification threshold</span>
                  <select value={prefs.auto_notify_severity} onChange={updatePref("auto_notify_severity")}>
                    {SEVERITIES.map((severity) => (
                      <option key={severity} value={severity}>
                        {severity === "NEVER" ? "Never notify automatically" : `${severity} and above`}
                      </option>
                    ))}
                  </select>
                </label>

                <div className="threshold-note">
                  <Info size={15} />
                  <span>
                    Current rule: automatically notify at <strong>{prefs.auto_notify_severity}</strong>{" "}
                    or above. A manual send from a report is always available.
                  </span>
                </div>
              </div>

              <div className="channel-settings">
                <span className="field-label">Channels</span>
                {CHANNELS.map((channel) => {
                  const Icon = channel.icon;
                  const enabled = Boolean(prefs[channel.enabled]);
                  return (
                    <div className={`channel-card ${enabled ? "enabled" : ""}`} key={channel.id}>
                      <button
                        type="button"
                        className="channel-head"
                        onClick={() => togglePrefChannel(channel)}
                      >
                        <span className="channel-name">
                          <Icon size={16} /> {channel.label}
                        </span>
                        <span className={`switch ${enabled ? "on" : ""}`} aria-hidden="true">
                          <i />
                        </span>
                      </button>
                      <label className="field compact">
                        <span>Recipient</span>
                        <input
                          value={prefs[channel.field] || ""}
                          onChange={updatePref(channel.field)}
                          placeholder={
                            channel.id === "email" ? "alerts@example.com" : "+1 555 010 0000"
                          }
                          disabled={!enabled}
                        />
                      </label>
                    </div>
                  );
                })}
              </div>
            </div>

            <div className="settings-foot">
              <small>Recipients are stored per account and never returned to other users.</small>
              <button type="submit" className="button button-primary" disabled={busy === "preferences"}>
                {busy === "preferences" ? (
                  <LoaderCircle size={16} className="spin" />
                ) : (
                  <Save size={16} />
                )}
                Save preferences
              </button>
            </div>
          </form>
        </section>

        <section className="card">
          <div className="card-head">
            <div>
              <h2>
                <Smartphone size={17} /> Test notification
              </h2>
              <p>Verify the configured path without running a new analysis.</p>
            </div>
          </div>
          <div className="segmented segmented-small">
            {["simulation", "live"].map((option) => (
              <button
                type="button"
                key={option}
                className={testMode === option ? "active" : ""}
                onClick={() => setTestMode(option)}
              >
                {option}
              </button>
            ))}
          </div>
          <div className="channel-row">
            {CHANNELS.map((channel) => {
              const Icon = channel.icon;
              return (
                <button
                  type="button"
                  key={channel.id}
                  className={`channel-toggle ${testChannels.includes(channel.id) ? "active" : ""}`}
                  onClick={() =>
                    setTestChannels((current) =>
                      current.includes(channel.id)
                        ? current.filter((item) => item !== channel.id)
                        : [...current, channel.id],
                    )
                  }
                >
                  <Icon size={15} /> {channel.label}
                </button>
              );
            })}
          </div>
          <button type="button" className="button button-secondary button-wide" onClick={sendTest} disabled={busy === "test"}>
            {busy === "test" ? <LoaderCircle size={16} className="spin" /> : <BellRing size={16} />}
            Send test
          </button>
          {testResult ? (
            <div className="test-result">
              <div className="test-result-head">
                <CheckCircle2 size={16} />
                <strong>{testResult.status}</strong>
                <span>{testResult.mode} mode</span>
              </div>
              <ul>
                {(testResult.log || []).map((entry, index) => (
                  <li key={index}>
                    <span>{entry.channel}</span>
                    <strong>{entry.status}</strong>
                    <small>{entry.detail}</small>
                  </li>
                ))}
              </ul>
            </div>
          ) : null}
        </section>

        <section className="card about-card">
          <div className="card-head">
            <div>
              <h2>
                <ShieldCheck size={17} /> Safety & privacy
              </h2>
              <p>How AudioMind handles evidence and alerts.</p>
            </div>
          </div>
          <ul className="about-list">
            <li>
              <Lock size={15} />
              <span>Passwords use PBKDF2-HMAC-SHA256 with a per-user salt; sessions are server-side.</span>
            </li>
            <li>
              <ShieldCheck size={15} />
              <span>Audio is linked only to the authenticated owner; history and exports enforce ownership.</span>
            </li>
            <li>
              <AlertTriangle size={15} />
              <span>Risk scores are decision support, not a certified emergency determination.</span>
            </li>
            <li>
              <BellRing size={15} />
              <span>Simulation is the default. Live dispatch requires server credentials and explicit mode.</span>
            </li>
          </ul>
        </section>
      </div>
    </div>
  );
}
