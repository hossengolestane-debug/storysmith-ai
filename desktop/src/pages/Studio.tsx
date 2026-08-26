import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { useVirtualizer } from "@tanstack/react-virtual";
import { api, type Chapter, type Character, type ContextPreview, type Dashboard, type Job, type Location, type Note, type Project, type Scene, type Secret, type StoryBible, type Tree } from "../api";
import { DiffReview } from "../components/DiffReview";
import { ManuscriptEditor, findReplace } from "../components/Editor";

type Panel =
  | "manuscript"
  | "bible"
  | "characters"
  | "world"
  | "relationships"
  | "timeline"
  | "plot"
  | "research"
  | "notes"
  | "rules"
  | "dashboard";

export function StudioPage({ projectId }: { projectId: string }) {
  const [project, setProject] = useState<Project | null>(null);
  const [dash, setDash] = useState<Dashboard | null>(null);
  const [tree, setTree] = useState<Tree | null>(null);
  const [scene, setScene] = useState<Scene | null>(null);
  const [bible, setBible] = useState<StoryBible | null>(null);
  const [characters, setCharacters] = useState<Character[]>([]);
  const [locations, setLocations] = useState<Location[]>([]);
  const [secrets, setSecrets] = useState<Secret[]>([]);
  const [notes, setNotes] = useState<Note[]>([]);
  const [panel, setPanel] = useState<Panel>("manuscript");
  const [focus, setFocus] = useState(false);
  const [saved, setSaved] = useState("Saved");
  const [job, setJob] = useState<Job | null>(null);
  const [stream, setStream] = useState("");
  const [palette, setPalette] = useState(false);
  const [search, setSearch] = useState(false);
  const [find, setFind] = useState("");
  const [replace, setReplace] = useState("");
  const [ctx, setCtx] = useState<ContextPreview | null>(null);
  const [showCtx, setShowCtx] = useState(false);
  const [history, setHistory] = useState<Awaited<ReturnType<typeof api.versions>>>([]);
  const [comment, setComment] = useState("");
  const [comments, setComments] = useState<Awaited<ReturnType<typeof api.comments>>>([]);
  const getSel = useRef<() => string>(() => "");
  const saveTimer = useRef<number | null>(null);
  const rtl = (project?.language || dash?.language) === "fa";

  const reload = useCallback(async () => {
    const [p, d, t, b, ch, loc, sec, n] = await Promise.all([
      api.project(projectId),
      api.dashboard(projectId),
      api.tree(projectId),
      api.bible(projectId),
      api.characters(projectId),
      api.locations(projectId),
      api.secrets(projectId),
      api.notes(projectId),
    ]);
    setProject(p);
    setDash(d);
    setTree(t);
    setBible(b);
    setCharacters(ch);
    setLocations(loc);
    setSecrets(sec);
    setNotes(n);
    if (!scene && t.scenes[0]) {
      const s = await api.scene(projectId, t.scenes[0].id);
      setScene(s);
    }
  }, [projectId, scene]);

  useEffect(() => {
    reload().catch((e) => console.error(e));
  }, [projectId]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "s") {
        e.preventDefault();
        if (scene) void persist(scene.content || "");
      }
      if ((e.ctrlKey || e.metaKey) && e.shiftKey && e.key.toLowerCase() === "g") {
        e.preventDefault();
        void generate("generate_scene");
      }
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setPalette(true);
      }
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "f") {
        e.preventDefault();
        setSearch(true);
      }
      if ((e.ctrlKey || e.metaKey) && e.shiftKey && e.key.toLowerCase() === "f") {
        e.preventDefault();
        setSearch(true);
      }
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "p") {
        e.preventDefault();
        setPalette(true);
      }
      if (e.key === "Escape") {
        setPalette(false);
        setSearch(false);
        setFocus(false);
        setShowCtx(false);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  });

  async function openScene(id: string) {
    const s = await api.scene(projectId, id);
    setScene(s);
    setPanel("manuscript");
    setHistory(await api.versions(projectId, id));
    setComments(await api.comments(projectId, id));
  }

  async function persist(html: string) {
    if (!scene) return;
    setSaved("Saving…");
    const next = await api.saveScene(projectId, scene.id, { content: html });
    setScene(next);
    setSaved(`Saved ${new Date().toLocaleTimeString()}`);
    setDash(await api.dashboard(projectId));
  }

  function onChange(html: string) {
    setScene((s) => (s ? { ...s, content: html } : s));
    setSaved("Editing…");
    if (saveTimer.current) window.clearTimeout(saveTimer.current);
    saveTimer.current = window.setTimeout(() => persist(html), 1400);
  }

  async function generate(job_type: string, extra: Record<string, string> = {}) {
    if (!scene && job_type !== "propose_idea") return;
    const created = await api.generate(projectId, { job_type, scene_id: scene?.id, chapter_id: scene?.chapter_id, ...extra });
    setJob(created);
    setStream("");
    const es = new EventSource(api.streamUrl(created.id));
    es.onmessage = (ev) => {
      const data = JSON.parse(ev.data);
      if (data.type === "token") setStream((t) => t + data.text);
      if (data.type === "replay") setStream(data.text);
      if (data.type === "reviewing" || data.status === "failed" || data.status === "canceled" || data.status === "completed") {
        es.close();
        api.job(created.id).then(setJob);
      }
    };
    es.onerror = () => {
      es.close();
      api.job(created.id).then(setJob);
    };
  }

  async function acceptDraft(text: string) {
    if (!scene) return;
    await api.accept(projectId, scene.id, wrap(text), job?.id);
    setJob(null);
    setStream("");
    await openScene(scene.id);
    setDash(await api.dashboard(projectId));
  }

  const chapter = tree?.chapters.find((c) => c.id === scene?.chapter_id);
  const tokens = job?.context_tokens || ctx?.tokens_used || 0;
  const budget = ctx?.token_budget || 32000;

  return (
    <>
      <div className={`studio ${focus ? "focus" : ""}`}>
        <aside className="tree">
          <h4>Studio</h4>
          {(["dashboard", "bible", "characters", "world", "relationships", "timeline", "plot", "research", "notes", "rules"] as Panel[]).map((p) => (
            <button key={p} className={`tree-item ${panel === p ? "on" : ""}`} onClick={() => setPanel(p)}>
              {label(p)}
            </button>
          ))}
          <h4>Manuscript</h4>
          <VirtualChapters
            tree={tree}
            sceneId={scene?.id}
            onOpen={openScene}
            onNewChapter={async () => {
              await api.saveChapter(projectId, { title: `Chapter ${(tree?.chapters.length || 0) + 1}` });
              setTree(await api.tree(projectId));
            }}
            onNewScene={async (chapterId) => {
              await api.createScene(projectId, { chapter_id: chapterId, title: "New scene" });
              setTree(await api.tree(projectId));
            }}
          />
        </aside>

        <section className="editor-wrap" style={{ minHeight: 0 }}>
          {panel === "manuscript" && scene && (
            <ManuscriptEditor
              content={scene.content || ""}
              rtl={rtl}
              placeholder="Begin the scene. Autosave is on."
              onChange={onChange}
              onReady={(fn) => {
                getSel.current = fn;
              }}
            />
          )}
          {panel === "dashboard" && dash && <DashboardView dash={dash} projectId={projectId} />}
          {panel === "bible" && bible && (
            <BibleView
              bible={bible}
              onSave={async (body) => setBible(await api.saveBible(projectId, body))}
              onLock={async (field, locked) => setBible(await api.lockBible(projectId, field, locked))}
            />
          )}
          {panel === "characters" && (
            <CharactersView
              projectId={projectId}
              characters={characters}
              onRefresh={async () => setCharacters(await api.characters(projectId))}
            />
          )}
          {panel === "world" && (
            <WorldView projectId={projectId} locations={locations} secrets={secrets} onRefresh={reload} />
          )}
          {panel === "relationships" && <RelationshipsView projectId={projectId} characters={characters} />}
          {panel === "timeline" && <TimelineView projectId={projectId} />}
          {panel === "plot" && <PlotView projectId={projectId} />}
          {panel === "research" && <ResearchView projectId={projectId} />}
          {panel === "notes" && (
            <NotesView
              notes={notes}
              onSave={async (n) => {
                await api.saveNote(projectId, n, n.id);
                setNotes(await api.notes(projectId));
              }}
            />
          )}
          {panel === "rules" && <RulesView projectId={projectId} />}
        </section>

        <aside className="inspector">
          <h4>Inspector</h4>
          {scene && panel === "manuscript" && (
            <>
              <div className="panel-card">
                <div className="field">
                  <label>Scene</label>
                  <input
                    value={scene.title || ""}
                    onChange={(e) => setScene({ ...scene, title: e.target.value })}
                    onBlur={() => api.saveScene(projectId, scene.id, { title: scene.title })}
                  />
                </div>
                <div className="field" style={{ marginTop: 8 }}>
                  <label>Purpose / function</label>
                  <textarea
                    value={scene.purpose || ""}
                    onChange={(e) => setScene({ ...scene, purpose: e.target.value })}
                    onBlur={() => api.saveScene(projectId, scene.id, { purpose: scene.purpose, narrative_function: scene.purpose })}
                  />
                </div>
                <div className="field">
                  <label>Conflict</label>
                  <input value={scene.conflict || ""} onChange={(e) => setScene({ ...scene, conflict: e.target.value })} onBlur={() => api.saveScene(projectId, scene.id, { conflict: scene.conflict })} />
                </div>
                <div className="field">
                  <label>Emotion</label>
                  <input value={scene.emotion || ""} onChange={(e) => setScene({ ...scene, emotion: e.target.value })} onBlur={() => api.saveScene(projectId, scene.id, { emotion: scene.emotion })} />
                </div>
                <div className="field">
                  <label>Hook</label>
                  <input value={scene.hook || ""} onChange={(e) => setScene({ ...scene, hook: e.target.value })} onBlur={() => api.saveScene(projectId, scene.id, { hook: scene.hook })} />
                </div>
                <div className="field">
                  <label>POV</label>
                  <select
                    value={scene.pov_character_id || ""}
                    onChange={(e) => {
                      const v = e.target.value;
                      setScene({ ...scene, pov_character_id: v });
                      void api.saveScene(projectId, scene.id, { pov_character_id: v });
                    }}
                  >
                    <option value="">—</option>
                    {characters.map((c) => (
                      <option key={c.id} value={c.id}>{c.name}</option>
                    ))}
                  </select>
                </div>
                <div className="field">
                  <label>Location</label>
                  <select
                    value={scene.location_id || ""}
                    onChange={(e) => {
                      const v = e.target.value;
                      setScene({ ...scene, location_id: v });
                      void api.saveScene(projectId, scene.id, { location_id: v });
                    }}
                  >
                    <option value="">—</option>
                    {locations.map((l) => (
                      <option key={l.id} value={l.id}>{l.name}</option>
                    ))}
                  </select>
                </div>
                <div className="meta">Words {scene.word_count || 0}{scene.target_words ? ` / ${scene.target_words}` : ""}</div>
              </div>
              <div className="panel-card">
                <div className="meta">AI actions</div>
                <div className="row-actions" style={{ marginTop: 8 }}>
                  <button className="btn btn-sm" onClick={() => generate("generate_chapter")}>Generate chapter</button>
                  <button className="btn btn-sm" onClick={() => generate("generate_scene")}>Generate scene</button>
                  <button className="btn btn-sm" onClick={() => generate("continue_scene")}>Continue</button>
                  <button className="btn btn-sm" onClick={() => generate("rewrite_chapter")}>Rewrite chapter</button>
                </div>
                <div className="row-actions" style={{ marginTop: 8 }}>
                  {["rewrite", "more_emotional", "less_emotional", "more_natural", "tension", "dialogue", "description", "shorten", "expand", "conversational"].map((action) => (
                    <button
                      key={action}
                      className="btn btn-sm"
                      onClick={() => generate("rewrite_selection", { action, selection: getSel.current() })}
                    >
                      {action.replaceAll("_", " ")}
                    </button>
                  ))}
                </div>
                {job && (
                  <div style={{ marginTop: 10 }}>
                    <div className="meta">Job {job.status}{job.model_name ? ` · ${job.model_name}` : ""}</div>
                    <div className="row-actions" style={{ marginTop: 6 }}>
                      <button className="btn btn-sm" onClick={() => api.cancelJob(job.id).then(setJob)}>Stop</button>
                      <button className="btn btn-sm" onClick={() => api.pauseJob(job.id).then(setJob)}>Pause</button>
                      <button className="btn btn-sm" onClick={() => api.resumeJob(job.id).then(setJob)}>Resume / Retry</button>
                    </div>
                    {job.error && <p className="warn">{job.error} Draft buffer is preserved.</p>}
                    {stream && <div className="diff-col" style={{ marginTop: 8, maxHeight: 160, overflow: "auto" }}>{stream}</div>}
                  </div>
                )}
              </div>
              {job?.status === "reviewing" && (
                <div className="panel-card">
                  <DiffReview
                    original={String(job.result?.original || scene.content || "")}
                    revised={String(job.result?.draft || stream)}
                    onAccept={() => acceptDraft(String(job.result?.draft || stream))}
                    onReject={() => setJob(null)}
                    onAcceptSelected={(t) => acceptDraft(t)}
                  />
                  {Array.isArray(job.result?.continuity) &&
                    (job.result.continuity as { message: string; severity: string }[]).map((iss, i) => (
                      <div key={i} className={`issue ${iss.severity}`}>{iss.message}</div>
                    ))}
                </div>
              )}
              <div className="panel-card">
                <button className="btn btn-sm" onClick={async () => { setCtx(await api.context(projectId, scene.id)); setShowCtx(true); }}>
                  AI context viewer
                </button>
                <div className="meta" style={{ marginTop: 8 }}>
                  Secrets in play: {secrets.filter((s) => !s.revealed).length} hidden · {secrets.filter((s) => s.revealed).length} revealed
                </div>
              </div>
              <div className="panel-card">
                <div className="meta">Notes on this scene</div>
                <textarea value={comment} onChange={(e) => setComment(e.target.value)} placeholder="Private comment — not sent to the model unless you paste it." />
                <button
                  className="btn btn-sm"
                  style={{ marginTop: 6 }}
                  onClick={async () => {
                    if (!comment.trim()) return;
                    await api.addComment(projectId, scene.id, comment, getSel.current());
                    setComment("");
                    setComments(await api.comments(projectId, scene.id));
                  }}
                >
                  Add comment
                </button>
                {comments.map((c) => (
                  <div key={c.id} className="meta" style={{ marginTop: 6 }}>{c.body}</div>
                ))}
              </div>
              <div className="panel-card">
                <div className="meta">Version history</div>
                {history.map((v) => (
                  <div key={v.id} className="lock-row" style={{ marginTop: 6 }}>
                    <span className="meta">v{v.version_number} · {v.source}</span>
                    <button className="btn btn-sm" onClick={() => api.restoreVersion(projectId, scene.id, v.id).then(setScene)}>Restore</button>
                  </div>
                ))}
                <button className="btn btn-sm" style={{ marginTop: 8 }} onClick={() => scene && api.versions(projectId, scene.id).then(setHistory)}>Refresh</button>
              </div>
            </>
          )}
          {panel !== "manuscript" && (
            <p className="meta">Select a scene in the manuscript tree to write. The inspector follows the active scene.</p>
          )}
        </aside>
      </div>

      <footer className="statusbar">
        <span className="topbar-book">{project?.title}{chapter ? ` · ${chapter.title}` : ""}</span>
        <span>{dash?.words?.toLocaleString() || 0} words</span>
        <span>{tokens}/{budget} context</span>
        <span>{saved}</span>
        <span style={{ marginLeft: "auto" }} />
        <button className="btn btn-sm btn-ghost" onClick={() => setFocus((f) => !f)}>{focus ? "Exit focus" : "Focus"}</button>
        <a className="btn btn-sm btn-ghost" href={api.exportDocxUrl(projectId)}>DOCX</a>
        <a className="btn btn-sm btn-ghost" href={api.exportMdUrl(projectId)}>Markdown</a>
        <a className="btn btn-sm btn-ghost" href={api.exportTxtUrl(projectId)}>TXT</a>
        <button className="btn btn-sm btn-ghost" onClick={() => api.backup(projectId).then(() => setSaved("Backup written"))}>Backup</button>
        <button className="btn btn-sm btn-ghost" onClick={() => api.archive(projectId).then((r) => setSaved(`Archive ${r.path}`))}>Archive</button>
        <Link className="btn btn-sm btn-ghost" to="/settings">Models</Link>
      </footer>

      {palette && (
        <Palette
          onClose={() => setPalette(false)}
          actions={[
            { label: "Generate scene", run: () => generate("generate_scene") },
            { label: "Generate chapter", run: () => generate("generate_chapter") },
            { label: "Continue scene", run: () => generate("continue_scene") },
            { label: "Story Bible", run: () => setPanel("bible") },
            { label: "Characters", run: () => setPanel("characters") },
            { label: "Dashboard", run: () => setPanel("dashboard") },
            { label: "Focus mode", run: () => setFocus(true) },
            { label: "Export DOCX", run: () => window.open(api.exportDocxUrl(projectId)) },
          ]}
        />
      )}
      {search && (
        <div className="modal-backdrop" onClick={() => setSearch(false)}>
          <div className="modal" onClick={(e) => e.stopPropagation()}>
            <h3>Find & replace</h3>
            <div className="field"><label>Find</label><input value={find} onChange={(e) => setFind(e.target.value)} /></div>
            <div className="field"><label>Replace</label><input value={replace} onChange={(e) => setReplace(e.target.value)} /></div>
            <div className="row-actions" style={{ marginTop: 12 }}>
              <button className="btn" onClick={() => scene && onChange(findReplace(scene.content || "", find, replace, false))}>Replace</button>
              <button className="btn" onClick={() => scene && onChange(findReplace(scene.content || "", find, replace, true))}>Replace all</button>
            </div>
          </div>
        </div>
      )}
      {showCtx && ctx && (
        <div className="modal-backdrop" onClick={() => setShowCtx(false)}>
          <div className="modal" onClick={(e) => e.stopPropagation()} style={{ width: "min(880px, 94vw)" }}>
            <h3>What will be sent</h3>
            <p className="meta">{ctx.tokens_used}/{ctx.token_budget} tokens · private notes excluded · research store excluded</p>
            {Object.entries(ctx.slots).map(([k, v]) => (
              <details key={k} open={k === "retrieved_memory"}>
                <summary>{k} · {ctx.parts[k] || 0} tok</summary>
                <pre style={{ whiteSpace: "pre-wrap", fontSize: 12 }}>{v}</pre>
              </details>
            ))}
          </div>
        </div>
      )}
    </>
  );
}

function VirtualChapters({
  tree,
  sceneId,
  onOpen,
  onNewChapter,
  onNewScene,
}: {
  tree: Tree | null;
  sceneId?: string;
  onOpen: (id: string) => void;
  onNewChapter: () => void;
  onNewScene: (chapterId: string) => void;
}) {
  const parent = useRef<HTMLDivElement>(null);
  const rows = useMemo(() => {
    if (!tree) return [];
    const out: { kind: "chapter" | "scene"; id: string; label: string; chapterId?: string }[] = [];
    for (const ch of tree.chapters) {
      out.push({ kind: "chapter", id: ch.id, label: ch.title });
      for (const sc of tree.scenes.filter((s) => s.chapter_id === ch.id)) {
        out.push({ kind: "scene", id: sc.id, label: sc.title || `Scene ${sc.number}`, chapterId: ch.id });
      }
    }
    return out;
  }, [tree]);
  const virtualizer = useVirtualizer({
    count: rows.length,
    getScrollElement: () => parent.current,
    estimateSize: () => 28,
    overscan: 12,
  });
  return (
    <div>
      <button className="btn btn-sm" onClick={onNewChapter}>+ Chapter</button>
      <div ref={parent} style={{ height: 360, overflow: "auto", marginTop: 8 }}>
        <div style={{ height: virtualizer.getTotalSize(), position: "relative" }}>
          {virtualizer.getVirtualItems().map((v) => {
            const row = rows[v.index];
            return (
              <div key={row.id} style={{ position: "absolute", top: 0, left: 0, width: "100%", transform: `translateY(${v.start}px)` }}>
                {row.kind === "chapter" ? (
                  <div className="lock-row">
                    <span className="tree-item">{row.label}</span>
                    <button className="btn btn-sm btn-ghost" onClick={() => onNewScene(row.id)}>+</button>
                  </div>
                ) : (
                  <button className={`tree-sub ${sceneId === row.id ? "on" : ""}`} onClick={() => onOpen(row.id)}>
                    {row.label}
                  </button>
                )}
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}

function Palette({ actions, onClose }: { actions: { label: string; run: () => void }[]; onClose: () => void }) {
  const [q, setQ] = useState("");
  const filtered = actions.filter((a) => a.label.toLowerCase().includes(q.toLowerCase()));
  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal" onClick={(e) => e.stopPropagation()}>
        <input className="palette-input" autoFocus placeholder="Command palette" value={q} onChange={(e) => setQ(e.target.value)} />
        <div className="palette-list">
          {filtered.map((a) => (
            <button
              key={a.label}
              onClick={() => {
                a.run();
                onClose();
              }}
            >
              {a.label}
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}

function DashboardView({ dash, projectId }: { dash: Dashboard; projectId: string }) {
  const [pw, setPw] = useState("");
  const [pwMsg, setPwMsg] = useState("");
  return (
    <div className="page">
      <h2 className="h1" style={{ fontSize: 28 }}>{dash.title}</h2>
      <div className="dash-grid">
        <div className="stat"><b>{dash.words.toLocaleString()}</b>Words</div>
        <div className="stat"><b>{dash.chapters}</b>Chapters</div>
        <div className="stat"><b>{dash.characters}</b>Characters</div>
        <div className="stat"><b>{dash.open_threads}</b>Open threads</div>
        <div className="stat"><b>{dash.continuity_warnings}</b>Continuity warnings</div>
        <div className="stat"><b>{dash.progress_pct}%</b>Toward {dash.target_word_count || "—"} words</div>
      </div>
      <div className="panel-card" style={{ marginTop: 18, maxWidth: 420 }}>
        <h3 style={{ marginTop: 0 }}>Project password</h3>
        <p className="meta">Optional. Stored as Argon2 — never plaintext. Used to lock the project locally.</p>
        <input type="password" value={pw} onChange={(e) => setPw(e.target.value)} placeholder="New password" />
        <div className="row-actions" style={{ marginTop: 8 }}>
          <button className="btn btn-sm" onClick={async () => { await api.setPassword(projectId, pw); setPwMsg("Password set"); }}>Protect</button>
          <button className="btn btn-sm" onClick={async () => { await api.unlock(projectId, pw); setPwMsg("Unlocked"); }}>Unlock</button>
        </div>
        {pwMsg && <p className="meta">{pwMsg}</p>}
      </div>
    </div>
  );
}

const BIBLE_FIELDS = [
  ["premise", "Premise"],
  ["themes", "Themes"],
  ["central_conflict", "Central conflict"],
  ["emotional_core", "Emotional core"],
  ["romantic_arc", "Romantic arc"],
  ["mystery_arc", "Mystery arc"],
  ["main_question", "Main question"],
  ["story_promise", "Story promise"],
  ["tone", "Tone"],
  ["narrative_style", "Narrative style"],
  ["ending_direction", "Ending direction"],
  ["major_twists", "Major twists"],
  ["inviolable_rules", "Inviolable rules"],
];

function BibleView({ bible, onSave, onLock }: { bible: StoryBible; onSave: (b: Partial<StoryBible>) => void; onLock: (f: string, locked: boolean) => void }) {
  const [local, setLocal] = useState(bible);
  useEffect(() => setLocal(bible), [bible]);
  const locked = new Set(local.locked_fields || []);
  return (
    <div className="page" style={{ overflow: "auto" }}>
      <h2 className="h1" style={{ fontSize: 28 }}>Story Bible</h2>
      <p className="lede">Lock a fact and the model will never change it. You can still edit locked fields yourself.</p>
      {BIBLE_FIELDS.map(([key, label]) => (
        <div className="field" key={key} style={{ marginBottom: 12 }}>
          <div className="lock-row">
            <label>{label}{locked.has(key) ? " · locked" : ""}</label>
            <button className="btn btn-sm" onClick={() => onLock(key, !locked.has(key))}>{locked.has(key) ? "Unlock" : "Lock"}</button>
          </div>
          <textarea
            value={String(local[key] || "")}
            onChange={(e) => setLocal({ ...local, [key]: e.target.value })}
            onBlur={() => onSave({ [key]: local[key] })}
          />
        </div>
      ))}
    </div>
  );
}

function CharactersView({ projectId, characters, onRefresh }: { projectId: string; characters: Character[]; onRefresh: () => void }) {
  const [cur, setCur] = useState<Character | null>(characters[0] || null);
  useEffect(() => {
    if (!cur && characters[0]) setCur(characters[0]);
  }, [characters, cur]);
  return (
    <div className="page" style={{ display: "grid", gridTemplateColumns: "220px 1fr", gap: 18, overflow: "auto" }}>
      <div>
        <button className="btn btn-sm" onClick={async () => { await api.saveCharacter(projectId, { name: "New character" }); onRefresh(); }}>
          + Character
        </button>
        {characters.map((c) => (
          <button key={c.id} className={`tree-item ${cur?.id === c.id ? "on" : ""}`} onClick={() => setCur(c)}>
            {c.name}
          </button>
        ))}
      </div>
      {cur && (
        <div>
          <div className="form-grid">
            {(["name", "role", "status", "identity", "appearance", "personality", "psychology", "story_goal", "motivation", "conflict", "secret", "arc_beginning", "arc_middle", "arc_final", "favorite_expressions", "forbidden_expressions"] as const).map((k) => (
              <div className="field span-2" key={k}>
                <label>{k.replaceAll("_", " ")}</label>
                <textarea
                  value={String(cur[k] || "")}
                  onChange={(e) => setCur({ ...cur, [k]: e.target.value })}
                  onBlur={() => cur.id && api.saveCharacter(projectId, cur, cur.id).then(onRefresh)}
                />
              </div>
            ))}
          </div>
          <h4>Voice profile</h4>
          {(["voice_speech_length", "voice_humor", "voice_sarcasm", "voice_formality", "voice_aggression", "voice_emotional_openness"] as const).map((k) => (
            <div className="slider-row" key={k}>
              <span>{k.replace("voice_", "").replaceAll("_", " ")}</span>
              <input type="range" min={1} max={10} value={Number(cur[k] || 5)} onChange={(e) => setCur({ ...cur, [k]: Number(e.target.value) })} onMouseUp={() => cur.id && api.saveCharacter(projectId, cur, cur.id)} />
              <span>{cur[k] || 5}</span>
            </div>
          ))}
          <label className="meta">
            <input type="checkbox" checked={!!cur.locked} onChange={(e) => { const next = { ...cur, locked: e.target.checked ? 1 : 0 }; setCur(next); if (cur.id) void api.saveCharacter(projectId, next, cur.id); }} /> Lock this character card
          </label>
        </div>
      )}
    </div>
  );
}

function WorldView({ projectId, locations, secrets, onRefresh }: { projectId: string; locations: Location[]; secrets: Secret[]; onRefresh: () => void }) {
  const [ln, setLn] = useState("");
  const [sn, setSn] = useState("");
  const [on, setOn] = useState("");
  return (
    <div className="page" style={{ overflow: "auto" }}>
      <h2 className="h1" style={{ fontSize: 28 }}>World</h2>
      <div className="form-grid">
        <div className="panel-card">
          <h3>Locations</h3>
          {locations.map((l) => <div key={l.id} className="meta">{l.name}</div>)}
          <input value={ln} onChange={(e) => setLn(e.target.value)} placeholder="Place name" />
          <button className="btn btn-sm" onClick={async () => { if (!ln) return; await api.saveLocation(projectId, { name: ln }); setLn(""); onRefresh(); }}>+ Location</button>
        </div>
        <div className="panel-card">
          <h3>Secrets</h3>
          {secrets.map((s) => <div key={s.id} className="meta">{s.title} {s.revealed ? "(revealed)" : "(hidden)"}</div>)}
          <input value={sn} onChange={(e) => setSn(e.target.value)} placeholder="Secret title" />
          <button className="btn btn-sm" onClick={async () => { if (!sn) return; await api.saveSecret(projectId, { title: sn }); setSn(""); onRefresh(); }}>+ Secret</button>
        </div>
        <div className="panel-card span-2">
          <h3>Objects</h3>
          <input value={on} onChange={(e) => setOn(e.target.value)} placeholder="Object name" />
          <button className="btn btn-sm" onClick={async () => { if (!on) return; await api.saveObject(projectId, { name: on }); setOn(""); onRefresh(); }}>+ Object</button>
        </div>
      </div>
    </div>
  );
}

function RelationshipsView({ projectId, characters }: { projectId: string; characters: Character[] }) {
  const [rows, setRows] = useState<Awaited<ReturnType<typeof api.relationships>>>([]);
  const [from, setFrom] = useState("");
  const [to, setTo] = useState("");
  useEffect(() => { api.relationships(projectId).then(setRows); }, [projectId]);
  return (
    <div className="page" style={{ overflow: "auto" }}>
      <h2 className="h1" style={{ fontSize: 28 }}>Relationships</h2>
      <div className="row-actions">
        <select value={from} onChange={(e) => setFrom(e.target.value)}>{characters.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}</select>
        <select value={to} onChange={(e) => setTo(e.target.value)}>{characters.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}</select>
        <button className="btn" onClick={async () => { if (!from || !to || from === to) return; await api.saveRelationship(projectId, { from_character_id: from, to_character_id: to }); setRows(await api.relationships(projectId)); }}>+</button>
      </div>
      {rows.map((r) => (
        <div key={r.id} className="panel-card">
          <div className="meta">{nameOf(characters, r.from_character_id)} → {nameOf(characters, r.to_character_id)}</div>
          {(["trust", "attraction", "conflict", "respect", "fear", "intimacy"] as const).map((k) => (
            <div className="slider-row" key={k}>
              <span>{k}</span>
              <input type="range" min={0} max={100} value={r[k]} onChange={(e) => setRows(rows.map((x) => x.id === r.id ? { ...x, [k]: Number(e.target.value) } : x))} onMouseUp={() => api.updateRelationship(projectId, r.id, { [k]: r[k] })} />
              <span>{r[k]}</span>
            </div>
          ))}
        </div>
      ))}
    </div>
  );
}

function TimelineView({ projectId }: { projectId: string }) {
  const [data, setData] = useState<{ events: { id?: string; title?: string; story_day?: number }[]; note: string } | null>(null);
  const [title, setTitle] = useState("");
  useEffect(() => { api.timeline(projectId).then(setData); }, [projectId]);
  return (
    <div className="page">
      <h2 className="h1" style={{ fontSize: 28 }}>Timeline</h2>
      <p className="lede">{data?.note}</p>
      {data?.events.map((e) => <div key={e.id} className="meta">Day {e.story_day ?? "?"} · {e.title}</div>)}
      <input value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Event title" />
      <button className="btn" onClick={async () => { await api.addTimeline(projectId, { title, story_day: 1 }); setData(await api.timeline(projectId)); }}>Add event</button>
    </div>
  );
}

function PlotView({ projectId }: { projectId: string }) {
  const [rows, setRows] = useState<Awaited<ReturnType<typeof api.threads>>>([]);
  const [title, setTitle] = useState("");
  useEffect(() => { api.threads(projectId).then(setRows); }, [projectId]);
  return (
    <div className="page">
      <h2 className="h1" style={{ fontSize: 28 }}>Plot / Acts</h2>
      {rows.map((t) => <div key={t.id} className="panel-card"><strong>{t.title}</strong><div className="meta">{t.status}</div></div>)}
      <input value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Open thread" />
      <button className="btn" onClick={async () => { await api.saveThread(projectId, { title }); setRows(await api.threads(projectId)); }}>+ Thread</button>
    </div>
  );
}

function ResearchView({ projectId }: { projectId: string }) {
  const [rows, setRows] = useState<Awaited<ReturnType<typeof api.research>>>([]);
  const [title, setTitle] = useState("");
  const [body, setBody] = useState("");
  useEffect(() => { api.research(projectId).then(setRows); }, [projectId]);
  return (
    <div className="page">
      <h2 className="h1" style={{ fontSize: 28 }}>Research library</h2>
      <p className="lede">Research is a separate store from canon. It is not sent to the model unless you later promote it.</p>
      {rows.map((r) => <div key={r.id} className="panel-card"><strong>{r.title}</strong><div className="meta">{r.body}</div></div>)}
      <div className="field"><label>Title</label><input value={title} onChange={(e) => setTitle(e.target.value)} /></div>
      <div className="field"><label>Notes</label><textarea value={body} onChange={(e) => setBody(e.target.value)} /></div>
      <button className="btn" onClick={async () => { await api.saveResearch(projectId, { title, body }); setRows(await api.research(projectId)); }}>Save research</button>
    </div>
  );
}

function NotesView({ notes, onSave }: { notes: Note[]; onSave: (n: Note) => void }) {
  const [title, setTitle] = useState("");
  const [body, setBody] = useState("");
  const [priv, setPriv] = useState(true);
  return (
    <div className="page">
      <h2 className="h1" style={{ fontSize: 28 }}>Author notes</h2>
      <p className="lede">Private notes are never sent to the model.</p>
      {notes.map((n) => <div key={n.id} className="panel-card"><strong>{n.title}</strong> {n.private ? <span className="meta">private</span> : null}<div>{n.body}</div></div>)}
      <div className="field"><label>Title</label><input value={title} onChange={(e) => setTitle(e.target.value)} /></div>
      <div className="field"><label>Body</label><textarea value={body} onChange={(e) => setBody(e.target.value)} /></div>
      <label className="meta"><input type="checkbox" checked={priv} onChange={(e) => setPriv(e.target.checked)} /> Private</label>
      <button className="btn" onClick={() => onSave({ title, body, private: priv ? 1 : 0, kind: "note" })}>Save note</button>
    </div>
  );
}

function RulesView({ projectId }: { projectId: string }) {
  const [data, setData] = useState<Awaited<ReturnType<typeof api.rules>> | null>(null);
  const [rule, setRule] = useState("");
  const [phrase, setPhrase] = useState("");
  useEffect(() => { api.rules(projectId).then(setData); }, [projectId]);
  return (
    <div className="page">
      <h2 className="h1" style={{ fontSize: 28 }}>Writing rules</h2>
      {data?.rules.map((r) => <div key={r.id} className="meta">{r.rule_text}</div>)}
      <input value={rule} onChange={(e) => setRule(e.target.value)} placeholder="A rule the model must honor" />
      <button className="btn" onClick={async () => { await api.addRule(projectId, rule); setData(await api.rules(projectId)); }}>Add rule</button>
      <h3>Forbidden phrases</h3>
      {data?.forbidden.map((f) => (
        <div key={f.id} className="lock-row">
          <span>{f.phrase}</span>
          <button className="btn btn-sm" onClick={async () => { await api.deleteForbidden(projectId, f.id); setData(await api.rules(projectId)); }}>Remove</button>
        </div>
      ))}
      <input value={phrase} onChange={(e) => setPhrase(e.target.value)} placeholder="e.g. a single tear" />
      <button className="btn" onClick={async () => { await api.addForbidden(projectId, phrase); setData(await api.rules(projectId)); }}>Forbid</button>
    </div>
  );
}

function label(p: Panel) {
  return ({
    manuscript: "Manuscript",
    bible: "Story Bible",
    characters: "Characters",
    world: "World",
    relationships: "Relationships",
    timeline: "Timeline",
    plot: "Plot / Acts",
    research: "Research",
    notes: "Notes",
    rules: "Writing rules",
    dashboard: "Dashboard",
  })[p];
}

function nameOf(characters: Character[], id: string) {
  return characters.find((c) => c.id === id)?.name || id.slice(0, 6);
}

function wrap(text: string) {
  if (text.includes("<p>") || text.includes("<h")) return text;
  return text.split(/\n{2,}/).map((p) => `<p>${p.replace(/\n/g, "<br/>")}</p>`).join("");
}
