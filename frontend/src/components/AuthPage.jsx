import { useState } from "react";
import {
  Activity,
  AlertTriangle,
  ArrowRight,
  AudioWaveform,
  CheckCircle2,
  Eye,
  EyeOff,
  KeyRound,
  Lock,
  Mail,
  ShieldCheck,
  Sparkles,
  User,
} from "lucide-react";
import { api } from "../api";

const FEATURES = [
  ["Nine-stage analysis", "Speech, speakers, sound events, music, sources, and context in one run."],
  ["Explainable risk", "A score, severity, factors, evidence, and a recommended response."],
  ["Safe notifications", "Simulation-first email, SMS, and voice dispatch."],
];

export default function AuthPage({ onAuth, health, notify }) {
  const [mode, setMode] = useState("login");
  const [showPassword, setShowPassword] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [resetOpen, setResetOpen] = useState(false);
  const [resetStage, setResetStage] = useState("request");
  const [resetInfo, setResetInfo] = useState(null);
  const [form, setForm] = useState({
    username: "",
    email: "",
    password: "",
    full_name: "",
    identifier: "",
    code: "",
    new_password: "",
  });

  const update = (key) => (event) => setForm((current) => ({ ...current, [key]: event.target.value }));

  async function submit(event) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      if (mode === "login") {
        const session = await api.login({ username: form.username.trim(), password: form.password });
        await onAuth(session);
      } else {
        const session = await api.register({
          username: form.username.trim(),
          email: form.email.trim(),
          password: form.password,
          full_name: form.full_name.trim(),
        });
        await onAuth(session);
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function requestReset(event) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      const data = await api.resetRequest(form.identifier.trim());
      setResetInfo(data);
      setResetStage("verify");
      if (data.debug_code) {
        setForm((current) => ({ ...current, code: data.debug_code }));
      }
      notify("A reset code has been issued.", "success");
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function verifyReset(event) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      await api.resetVerify({
        identifier: form.identifier.trim(),
        code: form.code.trim(),
        new_password: form.new_password,
      });
      setResetOpen(false);
      setResetStage("request");
      setResetInfo(null);
      setMode("login");
      notify("Password updated. Sign in with the new password.", "success");
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="auth-page">
      <div className="auth-atmosphere" aria-hidden="true">
        <div className="auth-orb auth-orb-one" />
        <div className="auth-orb auth-orb-two" />
        <div className="auth-grid" />
      </div>

      <section className="auth-brand">
        <div className="brand-lockup">
          <span className="brand-mark">
            <Activity size={28} />
          </span>
          <div>
            <strong>AudioMind</strong>
            <span>Audio intelligence · Safety monitoring</span>
          </div>
        </div>

        <div className="auth-hero">
          <span className="eyebrow">
            <Sparkles size={14} /> Context-aware audio analysis
          </span>
          <h1>
            Hear the whole story,
            <br />
            not just the transcript.
          </h1>
          <p>
            Upload or record audio and turn speech, speakers, environmental sound,
            music, and acoustic evidence into one explainable report.
          </p>
          <div className="auth-wave" aria-hidden="true">
            {Array.from({ length: 44 }).map((_, index) => (
              <span
                key={index}
                style={{
                  height: `${18 + Math.abs(Math.sin(index * 0.71)) * 58}%`,
                  animationDelay: `${index * 35}ms`,
                }}
              />
            ))}
          </div>
        </div>

        <div className="auth-features">
          {FEATURES.map(([title, body], index) => (
            <div className="auth-feature" key={title}>
              <span className="feature-index">0{index + 1}</span>
              <div>
                <strong>{title}</strong>
                <p>{body}</p>
              </div>
            </div>
          ))}
        </div>

        <div className="auth-footnote">
          <ShieldCheck size={16} />
          <span>
            Decision support only. AudioMind does not replace emergency services and is
            not certified for emergency response.
          </span>
        </div>
      </section>

      <section className="auth-panel-wrap">
        <div className="auth-panel">
          <div className="auth-panel-head">
            <span className="auth-icon">
              <AudioWaveform size={22} />
            </span>
            <div>
              <h2>{resetOpen ? "Reset your password" : mode === "login" ? "Welcome back" : "Create your account"}</h2>
              <p>
                {resetOpen
                  ? "Use the one-time code issued for your account."
                  : mode === "login"
                    ? "Sign in to continue to your analysis workspace."
                    : "Your audio and reports stay attached to your account."}
              </p>
            </div>
          </div>

          {health?.demo_mode ? (
            <div className="demo-hint">
              <CheckCircle2 size={15} />
              <span>
                Demo mode is on. Use <code>demo</code> / <code>Demo1234</code> after
                seeding the demo workspace.
              </span>
            </div>
          ) : null}

          {error ? (
            <div className="form-alert" role="alert">
              <AlertTriangle size={16} /> {error}
            </div>
          ) : null}

          {resetOpen ? (
            <form className="auth-form" onSubmit={resetStage === "request" ? requestReset : verifyReset}>
              <label className="field">
                <span>Username or email</span>
                <div className="input-wrap">
                  <Mail size={16} />
                  <input
                    value={form.identifier}
                    onChange={update("identifier")}
                    placeholder="you@example.com"
                    autoComplete="username"
                    required
                  />
                </div>
              </label>
              {resetStage === "verify" ? (
                <>
                  <label className="field">
                    <span>One-time code</span>
                    <div className="input-wrap">
                      <KeyRound size={16} />
                      <input
                        value={form.code}
                        onChange={update("code")}
                        placeholder="6-digit code"
                        inputMode="numeric"
                        required
                      />
                    </div>
                  </label>
                  <label className="field">
                    <span>New password</span>
                    <div className="input-wrap">
                      <Lock size={16} />
                      <input
                        type={showPassword ? "text" : "password"}
                        value={form.new_password}
                        onChange={update("new_password")}
                        placeholder="At least 8 characters with a digit"
                        autoComplete="new-password"
                        required
                      />
                      <button
                        type="button"
                        className="icon-button"
                        onClick={() => setShowPassword((value) => !value)}
                        aria-label="Toggle password visibility"
                      >
                        {showPassword ? <EyeOff size={16} /> : <Eye size={16} />}
                      </button>
                    </div>
                  </label>
                </>
              ) : null}
              {resetInfo?.debug_code ? (
                <p className="field-note">
                  Development code: <code>{resetInfo.debug_code}</code>
                </p>
              ) : null}
              <button className="button button-primary button-wide" type="submit" disabled={busy}>
                {busy ? "Working…" : resetStage === "request" ? "Send reset code" : "Update password"}
                <ArrowRight size={17} />
              </button>
              <button
                type="button"
                className="link-button"
                onClick={() => {
                  setResetOpen(false);
                  setResetStage("request");
                  setError("");
                }}
              >
                Back to sign in
              </button>
            </form>
          ) : (
            <>
              <div className="auth-tabs" role="tablist">
                <button
                  type="button"
                  className={mode === "login" ? "active" : ""}
                  onClick={() => {
                    setMode("login");
                    setError("");
                  }}
                >
                  Sign in
                </button>
                <button
                  type="button"
                  className={mode === "register" ? "active" : ""}
                  onClick={() => {
                    setMode("register");
                    setError("");
                  }}
                >
                  Register
                </button>
              </div>

              <form className="auth-form" onSubmit={submit}>
                {mode === "register" ? (
                  <label className="field">
                    <span>Full name</span>
                    <div className="input-wrap">
                      <User size={16} />
                      <input
                        value={form.full_name}
                        onChange={update("full_name")}
                        placeholder="Your name"
                        autoComplete="name"
                      />
                    </div>
                  </label>
                ) : null}
                <label className="field">
                  <span>{mode === "login" ? "Username or email" : "Username"}</span>
                  <div className="input-wrap">
                    <User size={16} />
                    <input
                      value={form.username}
                      onChange={update("username")}
                      placeholder={mode === "login" ? "demo" : "audiomind_user"}
                      autoComplete="username"
                      required
                    />
                  </div>
                </label>
                {mode === "register" ? (
                  <label className="field">
                    <span>Email</span>
                    <div className="input-wrap">
                      <Mail size={16} />
                      <input
                        type="email"
                        value={form.email}
                        onChange={update("email")}
                        placeholder="you@example.com"
                        autoComplete="email"
                        required
                      />
                    </div>
                  </label>
                ) : null}
                <label className="field">
                  <span>Password</span>
                  <div className="input-wrap">
                    <Lock size={16} />
                    <input
                      type={showPassword ? "text" : "password"}
                      value={form.password}
                      onChange={update("password")}
                      placeholder={mode === "register" ? "At least 8 characters with a digit" : "Your password"}
                      autoComplete={mode === "login" ? "current-password" : "new-password"}
                      required
                    />
                    <button
                      type="button"
                      className="icon-button"
                      onClick={() => setShowPassword((value) => !value)}
                      aria-label="Toggle password visibility"
                    >
                      {showPassword ? <EyeOff size={16} /> : <Eye size={16} />}
                    </button>
                  </div>
                </label>
                {mode === "login" ? (
                  <button
                    type="button"
                    className="link-button align-right"
                    onClick={() => {
                      setResetOpen(true);
                      setResetStage("request");
                      setError("");
                    }}
                  >
                    Forgot password?
                  </button>
                ) : null}
                <button className="button button-primary button-wide" type="submit" disabled={busy}>
                  {busy ? "Working…" : mode === "login" ? "Sign in" : "Create account"}
                  <ArrowRight size={17} />
                </button>
              </form>
            </>
          )}

          <div className="auth-panel-foot">
            <Lock size={13} />
            <span>Passwords are stored as PBKDF2-HMAC-SHA256 hashes. Sessions expire in 24 hours.</span>
          </div>
        </div>
      </section>
    </div>
  );
}
