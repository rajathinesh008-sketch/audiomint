import { useCallback, useEffect, useMemo, useState } from "react";
import { Activity } from "lucide-react";
import { api, clearToken, getToken, setToken } from "./api";
import AuthPage from "./components/AuthPage";
import Shell from "./components/Shell";
import Workspace from "./components/Workspace";
import ProcessingView from "./components/ProcessingView";
import ReportView from "./components/ReportView";
import HistoryView from "./components/HistoryView";
import SettingsView from "./components/SettingsView";
import Toast from "./components/Toast";

export default function App() {
  const [booting, setBooting] = useState(true);
  const [health, setHealth] = useState(null);
  const [user, setUser] = useState(null);
  const [view, setView] = useState("workspace");
  const [activeJob, setActiveJob] = useState(null);
  const [report, setReport] = useState(null);
  const [history, setHistory] = useState([]);
  const [settings, setSettings] = useState(null);
  const [toast, setToast] = useState(null);
  const [processingError, setProcessingError] = useState("");

  const notify = useCallback((message, type = "info") => {
    setToast({ message, type, id: Date.now() });
  }, []);

  const refreshHistory = useCallback(async () => {
    try {
      const data = await api.getHistory();
      setHistory(data.items || []);
    } catch (error) {
      if (error.status === 401) {
        setUser(null);
        clearToken();
      }
    }
  }, []);

  const refreshSettings = useCallback(async () => {
    try {
      const data = await api.getSettings();
      setSettings(data.settings);
    } catch (error) {
      if (error.status === 401) {
        setUser(null);
        clearToken();
      }
    }
  }, []);

  useEffect(() => {
    let mounted = true;
    async function bootstrap() {
      try {
        const healthData = await api.health();
        if (mounted) setHealth(healthData);
      } catch {
        // The auth screen still renders; the API error appears on submit.
      }
      if (getToken()) {
        try {
          const data = await api.me();
          if (mounted) {
            setUser(data.user);
            await refreshSettings();
            await refreshHistory();
          }
        } catch {
          clearToken();
        }
      }
      if (mounted) setBooting(false);
    }
    bootstrap();
    return () => {
      mounted = false;
    };
  }, [refreshHistory, refreshSettings]);

  const handleAuth = useCallback(
    async (session) => {
      setToken(session.token);
      setUser(session.user);
      setView("workspace");
      setActiveJob(null);
      setReport(null);
      await refreshSettings();
      await refreshHistory();
      notify(`Welcome, ${session.user.full_name || session.user.username}.`, "success");
    },
    [notify, refreshHistory, refreshSettings],
  );

  const handleLogout = useCallback(async () => {
    try {
      await api.logout();
    } catch {
      // Local state is cleared even if the server session already expired.
    }
    clearToken();
    setUser(null);
    setReport(null);
    setActiveJob(null);
    setView("workspace");
  }, []);

  const handleAnalyze = useCallback(
    async (file, title, source = "upload") => {
      setProcessingError("");
      const data = await api.uploadAudio(file, title, source);
      setActiveJob(data.job);
      setReport(null);
      setView("workspace");
      notify("Audio submitted. The nine-stage pipeline is running.", "info");
      return data;
    },
    [notify],
  );

  const handleComplete = useCallback(
    async (jobId) => {
      const data = await api.getResult(jobId);
      setReport(data);
      setActiveJob(null);
      await refreshHistory();
      notify("Analysis complete.", "success");
    },
    [notify, refreshHistory],
  );

  const handleProcessingFailed = useCallback((message) => {
    setProcessingError(message);
  }, []);

  const openHistory = useCallback(
    async (jobId) => {
      try {
        const data = await api.getHistoryDetail(jobId);
        if (!data.analysis) {
          notify("That analysis is not complete yet.", "warning");
          return;
        }
        setReport(data);
        setActiveJob(null);
        setView("report");
      } catch (error) {
        notify(error.message, "error");
      }
    },
    [notify],
  );

  const deleteHistoryItem = useCallback(
    async (jobId) => {
      await api.deleteHistory(jobId);
      await refreshHistory();
      notify("Analysis removed from history.", "success");
    },
    [notify, refreshHistory],
  );

  const startNew = useCallback(() => {
    setActiveJob(null);
    setReport(null);
    setProcessingError("");
    setView("workspace");
  }, []);

  const activeNav = view === "report" ? "workspace" : view;
  const content = useMemo(() => {
    if (view === "history") {
      return (
        <HistoryView
          items={history}
          onOpen={openHistory}
          onDelete={deleteHistoryItem}
          onRefresh={refreshHistory}
        />
      );
    }
    if (view === "settings") {
      return (
        <SettingsView
          settings={settings}
          user={user}
          onRefresh={refreshSettings}
          onUserUpdate={setUser}
          notify={notify}
        />
      );
    }
    if (activeJob) {
      return (
        <ProcessingView
          job={activeJob}
          onComplete={handleComplete}
          onFailed={handleProcessingFailed}
          onCancel={startNew}
        />
      );
    }
    if (report) {
      return (
        <ReportView
          report={report}
          onNew={startNew}
          onHistory={refreshHistory}
          notify={notify}
          settings={settings}
        />
      );
    }
    return (
      <Workspace
        onAnalyze={handleAnalyze}
        health={health}
        error={processingError}
      />
    );
  }, [
    activeJob,
    deleteHistoryItem,
    handleAnalyze,
    handleComplete,
    handleProcessingFailed,
    health,
    history,
    notify,
    openHistory,
    processingError,
    refreshHistory,
    report,
    settings,
    startNew,
    user,
    view,
  ]);

  if (booting) {
    return (
      <div className="boot-screen">
        <div className="boot-mark">
          <Activity size={34} />
        </div>
        <div>
          <h1>AudioMind</h1>
          <p>Preparing the audio intelligence workspace…</p>
        </div>
      </div>
    );
  }

  if (!user) {
    return (
      <>
        <AuthPage onAuth={handleAuth} health={health} notify={notify} />
        {toast ? <Toast toast={toast} onClose={() => setToast(null)} /> : null}
      </>
    );
  }

  return (
    <>
      <Shell
        user={user}
        active={activeNav}
        onNavigate={setView}
        onLogout={handleLogout}
        onNew={startNew}
      >
        {content}
      </Shell>
      {toast ? <Toast toast={toast} onClose={() => setToast(null)} /> : null}
    </>
  );
}
