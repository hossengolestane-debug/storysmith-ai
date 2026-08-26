import { useEffect, useState } from "react";
import { Link, Navigate, Route, Routes, useLocation, useParams } from "react-router-dom";
import { api, type OllamaStatus } from "./api";
import { copy, type Lang } from "./i18n";
import { DiagnosticsPage } from "./pages/Diagnostics";
import { HomePage } from "./pages/Home";
import { NewBookPage } from "./pages/NewBook";
import { SettingsPage } from "./pages/Settings";
import { StudioPage } from "./pages/Studio";

export function App() {
  const [theme, setTheme] = useState(() => localStorage.getItem("ss-theme") || "midnight");
  const [lang, setLang] = useState<Lang>(() => (localStorage.getItem("ss-lang") as Lang) || "en");
  const [ollama, setOllama] = useState<OllamaStatus | null>(null);
  const location = useLocation();

  useEffect(() => {
    document.documentElement.dataset.theme = theme === "midnight" ? "" : theme;
    document.documentElement.lang = lang;
    document.documentElement.dir = lang === "fa" ? "rtl" : "ltr";
    localStorage.setItem("ss-theme", theme);
    localStorage.setItem("ss-lang", lang);
  }, [theme, lang]);

  useEffect(() => {
    api.ollamaStatus().then(setOllama).catch(() => setOllama({ connected: false, url: "", models: [], status: "not_detected" }));
  }, [location.pathname]);

  const t = copy[lang];
  const inStudio = location.pathname.startsWith("/book/");

  return (
    <div className="app-shell">
      <header className="topbar">
        <Link to="/" className="brand">
          <div className="brand-mark">Story<span>Smith</span></div>
          <div className="brand-sub">AI · local</div>
        </Link>
        <div className="topbar-grow" />
        <span className="privacy-chip">{t.privacy}</span>
        <span className="meta" style={{ display: "flex", alignItems: "center", gap: 6 }}>
          <span className={`dot ${ollama?.connected ? "on" : ""}`} />
          {ollama?.connected ? t.connected : t.notDetected}
        </span>
        {!inStudio && (
          <>
            <Link className="btn btn-ghost btn-sm" to="/settings">Settings</Link>
            <Link className="btn btn-ghost btn-sm" to="/diagnostics">Diagnostics</Link>
            <select className="btn btn-sm" value={lang} onChange={(e) => setLang(e.target.value as Lang)}>
              <option value="en">English</option>
              <option value="fa">فارسی</option>
            </select>
            <select className="btn btn-sm" value={theme} onChange={(e) => setTheme(e.target.value)}>
              <option value="midnight">Midnight</option>
              <option value="light">Light</option>
              <option value="paper">Paper</option>
              <option value="forest">Forest</option>
              <option value="burgundy">Burgundy</option>
              <option value="obsidian">Obsidian</option>
              <option value="sepia">Sepia</option>
            </select>
          </>
        )}
      </header>
      <Routes>
        <Route path="/" element={<HomePage lang={lang} />} />
        <Route path="/new" element={<NewBookPage />} />
        <Route path="/book/:id/*" element={<StudioGate />} />
        <Route path="/settings" element={<SettingsPage />} />
        <Route path="/diagnostics" element={<DiagnosticsPage />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </div>
  );
}

function StudioGate() {
  const { id } = useParams();
  if (!id) return <Navigate to="/" replace />;
  return <StudioPage projectId={id} />;
}
