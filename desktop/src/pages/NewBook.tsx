import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { api, type Job } from "../api";

const STEPS = ["Identity", "Narrative", "Intensity", "Idea", "Review"];
const SLIDERS = ["romance", "drama", "mystery", "humor", "action", "suspense", "emotional"] as const;

export function NewBookPage() {
  const nav = useNavigate();
  const [step, setStep] = useState(0);
  const [busy, setBusy] = useState(false);
  const [proposal, setProposal] = useState<Record<string, unknown> | null>(null);
  const [form, setForm] = useState({
    title: "",
    working_title: "",
    language: "en",
    genre: "literary",
    secondary_genres: "" as string,
    target_word_count: 80000,
    target_chapters: 24,
    avg_chapter_length: 3300,
    pov: "third-limited",
    tense: "past",
    narrative_voice: "close literary",
    intensity: { romance: 3, drama: 6, mystery: 5, humor: 2, action: 3, suspense: 5, emotional: 6 },
    core_idea: "",
  });

  function set<K extends keyof typeof form>(key: K, value: (typeof form)[K]) {
    setForm((f) => ({ ...f, [key]: value }));
  }

  async function propose() {
    setBusy(true);
    try {
      const created = await api.createProject(payload());
      const job = await api.generate(created.id, {
        job_type: "propose_idea",
        core_idea: form.core_idea,
        language: form.language,
      });
      const done = await waitJob(job.id);
      setProposal((done.result?.proposal as Record<string, unknown>) || { error: done.error });
      nav(`/book/${created.id}`, { replace: true, state: { proposal: done.result?.proposal } });
    } catch (e) {
      alert(String((e as Error).message));
    } finally {
      setBusy(false);
    }
  }

  function payload() {
    return {
      title: form.title || "Untitled",
      working_title: form.working_title || undefined,
      language: form.language,
      genre: form.genre,
      secondary_genres: form.secondary_genres.split(",").map((s) => s.trim()).filter(Boolean),
      target_word_count: Number(form.target_word_count) || undefined,
      target_chapters: Number(form.target_chapters) || undefined,
      avg_chapter_length: Number(form.avg_chapter_length) || undefined,
      pov: form.pov,
      tense: form.tense,
      narrative_voice: form.narrative_voice,
      intensity: form.intensity,
      core_idea: form.core_idea,
    };
  }

  async function createOnly() {
    setBusy(true);
    try {
      const p = await api.createProject(payload());
      nav(`/book/${p.id}`, { replace: true });
    } catch (e) {
      alert(String((e as Error).message));
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="page">
      <div className="wizard page-narrow">
        <h1 className="h1">New Book</h1>
        <p className="lede">The idea becomes a bible, not a generated novel. You remain the author.</p>
        <div className="wizard-nav">
          {STEPS.map((s, i) => (
            <button key={s} className={`step-dot ${i === step ? "on" : ""}`} onClick={() => setStep(i)}>
              {i + 1}. {s}
            </button>
          ))}
        </div>

        {step === 0 && (
          <div className="form-grid">
            <div className="field span-2">
              <label>Title</label>
              <input value={form.title} onChange={(e) => set("title", e.target.value)} placeholder="The book’s public title" />
            </div>
            <div className="field">
              <label>Working title</label>
              <input value={form.working_title} onChange={(e) => set("working_title", e.target.value)} />
            </div>
            <div className="field">
              <label>Language</label>
              <select value={form.language} onChange={(e) => set("language", e.target.value)}>
                <option value="en">English</option>
                <option value="fa">Persian / فارسی</option>
              </select>
            </div>
            <div className="field">
              <label>Genre</label>
              <input value={form.genre} onChange={(e) => set("genre", e.target.value)} placeholder="romance, mystery, fantasy…" />
            </div>
            <div className="field">
              <label>Secondary genres</label>
              <input value={form.secondary_genres} onChange={(e) => set("secondary_genres", e.target.value)} placeholder="comma separated" />
            </div>
          </div>
        )}

        {step === 1 && (
          <div className="form-grid">
            <div className="field">
              <label>Point of view</label>
              <select value={form.pov} onChange={(e) => set("pov", e.target.value)}>
                <option value="first">First person</option>
                <option value="third-limited">Third limited</option>
                <option value="third-omniscient">Third omniscient</option>
                <option value="multiple">Multiple</option>
              </select>
            </div>
            <div className="field">
              <label>Tense</label>
              <select value={form.tense} onChange={(e) => set("tense", e.target.value)}>
                <option value="past">Past</option>
                <option value="present">Present</option>
              </select>
            </div>
            <div className="field span-2">
              <label>Narrative voice</label>
              <input value={form.narrative_voice} onChange={(e) => set("narrative_voice", e.target.value)} />
            </div>
            <div className="field">
              <label>Target words</label>
              <input type="number" value={form.target_word_count} onChange={(e) => set("target_word_count", Number(e.target.value))} />
            </div>
            <div className="field">
              <label>Target chapters</label>
              <input type="number" value={form.target_chapters} onChange={(e) => set("target_chapters", Number(e.target.value))} />
            </div>
            <div className="field">
              <label>Average chapter length</label>
              <input type="number" value={form.avg_chapter_length} onChange={(e) => set("avg_chapter_length", Number(e.target.value))} />
            </div>
          </div>
        )}

        {step === 2 && (
          <div>
            {SLIDERS.map((key) => (
              <div className="slider-row" key={key} style={{ marginBottom: 10 }}>
                <span style={{ textTransform: "capitalize" }}>{key}</span>
                <input
                  type="range"
                  min={0}
                  max={10}
                  value={form.intensity[key]}
                  onChange={(e) =>
                    set("intensity", { ...form.intensity, [key]: Number(e.target.value) })
                  }
                />
                <span>{form.intensity[key]}</span>
              </div>
            ))}
          </div>
        )}

        {step === 3 && (
          <div className="field">
            <label>Core story idea</label>
            <textarea
              value={form.core_idea}
              onChange={(e) => set("core_idea", e.target.value)}
              placeholder="A sentence or two. StorySmith may propose a premise — it will not write the book."
              style={{ minHeight: 160 }}
            />
          </div>
        )}

        {step === 4 && (
          <div className="panel-card">
            <h3 style={{ marginTop: 0, fontFamily: "var(--font-serif)" }}>{form.title || "Untitled"}</h3>
            <dl className="kvs">
              <dt>Language</dt><dd>{form.language === "fa" ? "Persian" : "English"}</dd>
              <dt>Genre</dt><dd>{form.genre}</dd>
              <dt>POV / tense</dt><dd>{form.pov} · {form.tense}</dd>
              <dt>Target</dt><dd>{form.target_word_count.toLocaleString()} words</dd>
              <dt>Idea</dt><dd>{form.core_idea || "—"}</dd>
            </dl>
            {proposal && <pre style={{ whiteSpace: "pre-wrap" }}>{JSON.stringify(proposal, null, 2)}</pre>}
          </div>
        )}

        <div className="row-actions" style={{ marginTop: 24 }}>
          {step > 0 && <button className="btn" onClick={() => setStep(step - 1)}>Back</button>}
          {step < 4 && <button className="btn btn-primary" onClick={() => setStep(step + 1)}>Continue</button>}
          {step === 4 && (
            <>
              <button className="btn btn-primary" disabled={busy} onClick={createOnly}>Create book</button>
              <button className="btn" disabled={busy || !form.core_idea} onClick={propose}>
                Propose premise (does not write the book)
              </button>
            </>
          )}
        </div>
      </div>
    </main>
  );
}

async function waitJob(id: string, timeoutMs = 120000): Promise<Job> {
  const start = Date.now();
  while (Date.now() - start < timeoutMs) {
    const job = await api.job(id);
    if (["completed", "failed", "canceled", "reviewing"].includes(job.status)) return job;
    await new Promise((r) => setTimeout(r, 400));
  }
  throw new Error("Proposal timed out. You can still open the book.");
}
