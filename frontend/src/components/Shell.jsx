import { useState } from "react";
import {
  Activity,
  AudioWaveform,
  History,
  LayoutDashboard,
  LogOut,
  Menu,
  Plus,
  Settings,
  ShieldAlert,
  X,
} from "lucide-react";

const NAV = [
  { id: "workspace", label: "Workspace", icon: LayoutDashboard, hint: "Analyse audio" },
  { id: "history", label: "History", icon: History, hint: "Previous reports" },
  { id: "settings", label: "Settings", icon: Settings, hint: "Profile & alerts" },
];

export default function Shell({ user, active, onNavigate, onLogout, onNew, children }) {
  const [mobileOpen, setMobileOpen] = useState(false);
  const initials = (user.full_name || user.username || "A")
    .split(" ")
    .map((part) => part[0])
    .join("")
    .slice(0, 2)
    .toUpperCase();

  function navigate(id) {
    onNavigate(id);
    setMobileOpen(false);
  }

  return (
    <div className="app-shell">
      <aside className={`sidebar ${mobileOpen ? "open" : ""}`}>
        <div className="sidebar-brand">
          <span className="brand-mark">
            <Activity size={24} />
          </span>
          <div>
            <strong>AudioMind</strong>
            <span>Intelligence workspace</span>
          </div>
          <button
            type="button"
            className="icon-button sidebar-close"
            onClick={() => setMobileOpen(false)}
            aria-label="Close navigation"
          >
            <X size={18} />
          </button>
        </div>

        <button type="button" className="button button-primary sidebar-new" onClick={onNew}>
          <Plus size={17} />
          New analysis
        </button>

        <nav className="sidebar-nav" aria-label="Primary navigation">
          {NAV.map((item) => {
            const Icon = item.icon;
            return (
              <button
                type="button"
                key={item.id}
                className={`nav-item ${active === item.id ? "active" : ""}`}
                onClick={() => navigate(item.id)}
              >
                <span className="nav-icon">
                  <Icon size={18} />
                </span>
                <span>
                  <strong>{item.label}</strong>
                  <small>{item.hint}</small>
                </span>
              </button>
            );
          })}
        </nav>

        <div className="sidebar-status">
          <div className="status-row">
            <ShieldAlert size={16} />
            <span>Decision support prototype</span>
          </div>
          <p>Not a certified emergency service. Always verify evidence before escalation.</p>
        </div>

        <div className="sidebar-user">
          <span className="avatar">{initials}</span>
          <div>
            <strong>{user.full_name || user.username}</strong>
            <span>{user.email}</span>
          </div>
          <button type="button" className="icon-button" onClick={onLogout} aria-label="Sign out">
            <LogOut size={17} />
          </button>
        </div>
      </aside>

      {mobileOpen ? (
        <button
          type="button"
          className="sidebar-backdrop"
          onClick={() => setMobileOpen(false)}
          aria-label="Close navigation"
        />
      ) : null}

      <div className="main-shell">
        <header className="mobile-bar">
          <button
            type="button"
            className="icon-button"
            onClick={() => setMobileOpen(true)}
            aria-label="Open navigation"
          >
            <Menu size={20} />
          </button>
          <span className="mobile-brand">
            <AudioWaveform size={18} /> AudioMind
          </span>
          <span className="avatar small">{initials}</span>
        </header>
        <main className="main-content">{children}</main>
      </div>
    </div>
  );
}
