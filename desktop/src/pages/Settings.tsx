import { useEffect, useState } from "react";
import { api, type Hardware, type ModelInfo, type OllamaStatus } from "../api";

function RestoreArchive() {
  const [path, setPath] = useState("");
  const [out, setOut] = useState("");
  return (
    <div>
      <input value={path} onChange={(e) => setPath(e.target.value)} placeholder="Full path to .storysmith file" />
      <button
        className="btn btn-sm"
        style={{ marginTop: 8 }}
        onClick={async () => {
          try {
            const r = await api.restoreArchive(path);
            setOut(JSON.stringify(r));
          } catch (e) {
            setOut(String((e as Error).message));
          }
        }}
      >
        Restore
      </button>
      {out && <p className="meta">{out}</p>}
    </div>
  );
}

const ROLES = [
  ["planning", "Story Planning"],
  ["writing", "Chapter Writing"],
  ["editing", "Editing"],
  ["continuity", "Continuity Review"],
  ["dialogue", "Dialogue Review"],
  ["summarization", "Summarization"],
  ["embedding", "Embedding"],
] as const;

export function SettingsPage() {
  const [url, setUrl] = useState("http://127.0.0.1:11434");
  const [status, setStatus] = useState<OllamaStatus | null>(null);
  const [models, setModels] = useState<ModelInfo[]>([]);
  const [assignments, setAssignments] = useState<Record<string, string | null>>({});
  const [hw, setHw] = useState<Hardware | null>(null);
  const [settings, setSettings] = useState<Record<string, string>>({});
  const [msg, setMsg] = useState("");

  async function refresh() {
    const [s, m, h, st] = await Promise.all([
      api.ollamaStatus(),
      api.models(),
      api.hardware(),
      api.settings(),
    ]);
    setStatus(s);
    setUrl(s.url);
    setModels(m.models);
    setAssignments(m.assignments);
    setHw(h);
    setSettings(st);
  }

  useEffect(() => {
    refresh().catch((e) => setMsg(String(e)));
  }, []);

  return (
    <main className="page">
      <div className="page-narrow">
        <h1 className="h1">Models & privacy</h1>
        <p className="lede">Ollama is the only required provider. StorySmith will never auto-download a model.</p>
        <div className="banner" style={{ margin: "16px 0" }}>
          Manuscripts stay on this computer. Change the URL only if Ollama listens elsewhere on localhost.
        </div>

        <div className="panel-card">
          <div className="lock-row">
            <strong>Ollama</strong>
            <span className="meta" style={{ display: "flex", alignItems: "center", gap: 8 }}>
              <span className={`dot ${status?.connected ? "on" : ""}`} />
              {status?.connected ? `Connected · ${status.models.length} models` : "Not detected"}
            </span>
          </div>
          <div className="field" style={{ marginTop: 12 }}>
            <label>Custom URL</label>
            <input value={url} onChange={(e) => setUrl(e.target.value)} />
          </div>
          <div className="row-actions" style={{ marginTop: 10 }}>
            <button className="btn" onClick={() => api.setOllamaUrl(url).then(setStatus)}>Save URL</button>
            <button className="btn" onClick={() => api.ollamaTest().then(setStatus)}>Test connection</button>
            <button className="btn" onClick={() => refresh()}>Refresh models</button>
          </div>
        </div>

        <div className="panel-card">
          <h3 style={{ marginTop: 0 }}>Model assignments</h3>
          <p className="meta">Each job type can use a different installed model. Nothing is hardcoded.</p>
          {ROLES.map(([role, label]) => (
            <div className="field" key={role} style={{ marginTop: 10 }}>
              <label>{label}</label>
              <select
                value={assignments[role] || ""}
                onChange={async (e) => {
                  const next = e.target.value || null;
                  const res = await api.assignModel(role, next);
                  setAssignments(res.assignments);
                }}
              >
                <option value="">— use first available —</option>
                {models.map((m) => (
                  <option key={m.name} value={m.name}>
                    {m.name} {m.parameter_size ? `(${m.parameter_size})` : ""}
                  </option>
                ))}
              </select>
            </div>
          ))}
        </div>

        {hw && (
          <div className="panel-card">
            <h3 style={{ marginTop: 0 }}>Hardware profile</h3>
            <dl className="kvs">
              <dt>CPU</dt><dd>{hw.cpu_cores} threads</dd>
              <dt>RAM</dt><dd>{hw.ram_gb} GB</dd>
              <dt>GPU</dt><dd>{hw.gpu_name || "None detected"} · {hw.vram_gb} GB VRAM</dd>
              <dt>Disk free</dt><dd>{hw.disk_free_gb} GB</dd>
              <dt>Recommended</dt><dd style={{ textTransform: "capitalize" }}>{hw.recommended_tier}</dd>
            </dl>
            <p className="meta">{hw.recommendation}</p>
          </div>
        )}

        <div className="panel-card">
          <h3 style={{ marginTop: 0 }}>Studio defaults</h3>
          <div className="field">
            <label>Persian style</label>
            <select
              value={settings.persian_style || "mixed"}
              onChange={async (e) => {
                const next = { ...settings, persian_style: e.target.value };
                setSettings(await api.saveSettings(next));
              }}
            >
              <option value="formal">Formal</option>
              <option value="conversational">Conversational</option>
              <option value="mixed">Mixed</option>
            </select>
          </div>
          <div className="field" style={{ marginTop: 10 }}>
            <label>Default context budget</label>
            <input
              value={settings.default_context_tokens || "32000"}
              onChange={(e) => setSettings({ ...settings, default_context_tokens: e.target.value })}
              onBlur={() => api.saveSettings(settings)}
            />
          </div>
        </div>
        <div className="panel-card">
          <h3 style={{ marginTop: 0 }}>Restore .storysmith archive</h3>
          <p className="meta">Integrity-checked zip restore. Does not overwrite an existing project folder.</p>
          <RestoreArchive />
        </div>
        {msg && <p className="warn">{msg}</p>}
      </div>
    </main>
  );
}
