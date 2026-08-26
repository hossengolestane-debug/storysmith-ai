import { useEffect, useState } from "react";
import { api } from "../api";

export function DiagnosticsPage() {
  const [data, setData] = useState<Record<string, unknown> | null>(null);
  const [err, setErr] = useState("");

  useEffect(() => {
    api.diagnostics().then(setData).catch((e) => setErr(String(e)));
  }, []);

  return (
    <main className="page">
      <div className="page-narrow">
        <h1 className="h1">Developer diagnostics</h1>
        <p className="lede">Ollama, database, vector store, models, context size, job queue, and recent logs. Manuscript text is not logged unless debug mode is on.</p>
        {err && <p className="warn">{err}</p>}
        {data && (
          <>
            <div className="panel-card">
              <dl className="kvs">
                <dt>Ollama</dt>
                <dd>{JSON.stringify((data.ollama as { status?: string })?.status)}</dd>
                <dt>Vector DB</dt>
                <dd>{String(data.vector_store)}</dd>
                <dt>Context budget</dt>
                <dd>{String(data.context_budget)}</dd>
                <dt>Catalog</dt>
                <dd>{data.catalog_open ? "open" : "closed"}</dd>
                <dt>Data dir</dt>
                <dd>{String(data.data_dir)}</dd>
              </dl>
            </div>
            <div className="panel-card">
              <h3 style={{ marginTop: 0 }}>Model assignments</h3>
              <pre style={{ whiteSpace: "pre-wrap" }}>{JSON.stringify(data.assignments, null, 2)}</pre>
            </div>
            <div className="panel-card">
              <h3 style={{ marginTop: 0 }}>Job queue</h3>
              <pre style={{ whiteSpace: "pre-wrap" }}>{JSON.stringify(data.jobs, null, 2)}</pre>
            </div>
            <div className="panel-card">
              <h3 style={{ marginTop: 0 }}>Logs (tail)</h3>
              <pre style={{ whiteSpace: "pre-wrap", fontSize: 12 }}>{String(data.log_tail || "")}</pre>
            </div>
          </>
        )}
      </div>
    </main>
  );
}
