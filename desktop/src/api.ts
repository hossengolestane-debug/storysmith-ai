const BASE = import.meta.env.VITE_API_URL || "http://127.0.0.1:17890";

async function req<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers || {}),
    },
  });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(text || res.statusText);
  }
  const ct = res.headers.get("content-type") || "";
  if (ct.includes("application/json")) return res.json() as Promise<T>;
  return res as unknown as T;
}

export const api = {
  base: BASE,
  health: () => req<Health>("/api/health"),
  settings: () => req<Record<string, string>>("/api/settings"),
  saveSettings: (body: Record<string, string>) =>
    req<Record<string, string>>("/api/settings", { method: "PUT", body: JSON.stringify(body) }),
  hardware: () => req<Hardware>("/api/hardware"),
  diagnostics: () => req<Diagnostics>("/api/diagnostics"),
  ollamaStatus: () => req<OllamaStatus>("/api/ollama/status"),
  ollamaTest: () => req<OllamaStatus>("/api/ollama/test", { method: "POST" }),
  setOllamaUrl: (url: string) => req<OllamaStatus>("/api/ollama/url", { method: "PUT", body: JSON.stringify({ url }) }),
  models: () => req<{ models: ModelInfo[]; assignments: Record<string, string | null>; connected: boolean }>("/api/ollama/models"),
  assignModel: (role: string, model_name: string | null) =>
    req<{ assignments: Record<string, string | null> }>("/api/ollama/assignments", {
      method: "PUT",
      body: JSON.stringify({ role, model_name }),
    }),
  projects: () => req<Project[]>("/api/projects"),
  createProject: (body: NewBook) => req<Project>("/api/projects", { method: "POST", body: JSON.stringify(body) }),
  project: (id: string) => req<Project>(`/api/projects/${id}`),
  dashboard: (id: string) => req<Dashboard>(`/api/projects/${id}/dashboard`),
  bible: (id: string) => req<StoryBible>(`/api/projects/${id}/bible`),
  saveBible: (id: string, body: Partial<StoryBible>) =>
    req<StoryBible>(`/api/projects/${id}/bible`, { method: "PUT", body: JSON.stringify(body) }),
  lockBible: (id: string, field: string, locked: boolean) =>
    req<StoryBible>(`/api/projects/${id}/bible/lock`, { method: "POST", body: JSON.stringify({ field, locked }) }),
  characters: (id: string) => req<Character[]>(`/api/projects/${id}/characters`),
  saveCharacter: (id: string, body: Partial<Character>, cid?: string) =>
    cid
      ? req<Character>(`/api/projects/${id}/characters/${cid}`, { method: "PUT", body: JSON.stringify(body) })
      : req<Character>(`/api/projects/${id}/characters`, { method: "POST", body: JSON.stringify(body) }),
  relationships: (id: string) => req<Relationship[]>(`/api/projects/${id}/relationships`),
  saveRelationship: (id: string, body: Partial<Relationship>) =>
    req<Relationship>(`/api/projects/${id}/relationships`, { method: "POST", body: JSON.stringify(body) }),
  updateRelationship: (id: string, rid: string, body: Partial<Relationship>) =>
    req<Relationship>(`/api/projects/${id}/relationships/${rid}`, { method: "PUT", body: JSON.stringify(body) }),
  locations: (id: string) => req<Location[]>(`/api/projects/${id}/locations`),
  saveLocation: (id: string, body: Partial<Location>, lid?: string) =>
    lid
      ? req<Location>(`/api/projects/${id}/locations/${lid}`, { method: "PUT", body: JSON.stringify(body) })
      : req<Location>(`/api/projects/${id}/locations`, { method: "POST", body: JSON.stringify(body) }),
  objects: (id: string) => req<StoryObject[]>(`/api/projects/${id}/objects`),
  saveObject: (id: string, body: Partial<StoryObject>) =>
    req<StoryObject>(`/api/projects/${id}/objects`, { method: "POST", body: JSON.stringify(body) }),
  secrets: (id: string) => req<Secret[]>(`/api/projects/${id}/secrets`),
  saveSecret: (id: string, body: Partial<Secret>, sid?: string) =>
    sid
      ? req<Secret>(`/api/projects/${id}/secrets/${sid}`, { method: "PUT", body: JSON.stringify(body) })
      : req<Secret>(`/api/projects/${id}/secrets`, { method: "POST", body: JSON.stringify(body) }),
  threads: (id: string) => req<PlotThread[]>(`/api/projects/${id}/threads`),
  saveThread: (id: string, body: Partial<PlotThread>) =>
    req<PlotThread>(`/api/projects/${id}/threads`, { method: "POST", body: JSON.stringify(body) }),
  tree: (id: string) => req<Tree>(`/api/projects/${id}/tree`),
  chapters: (id: string) => req<Chapter[]>(`/api/projects/${id}/chapters`),
  saveChapter: (id: string, body: Partial<Chapter>, cid?: string) =>
    cid
      ? req<Chapter>(`/api/projects/${id}/chapters/${cid}`, { method: "PUT", body: JSON.stringify(body) })
      : req<Chapter>(`/api/projects/${id}/chapters`, { method: "POST", body: JSON.stringify(body) }),
  scene: (id: string, sid: string) => req<Scene>(`/api/projects/${id}/scenes/${sid}`),
  saveScene: (id: string, sid: string, body: Partial<Scene>) =>
    req<Scene>(`/api/projects/${id}/scenes/${sid}`, { method: "PUT", body: JSON.stringify(body) }),
  createScene: (id: string, body: Partial<Scene>) =>
    req<Scene>(`/api/projects/${id}/scenes`, { method: "POST", body: JSON.stringify(body) }),
  versions: (id: string, sid: string) => req<SceneVersion[]>(`/api/projects/${id}/scenes/${sid}/versions`),
  restoreVersion: (id: string, sid: string, version_id: string) =>
    req<Scene>(`/api/projects/${id}/scenes/${sid}/restore`, { method: "POST", body: JSON.stringify({ version_id }) }),
  comments: (id: string, sid: string) => req<Comment[]>(`/api/projects/${id}/scenes/${sid}/comments`),
  addComment: (id: string, sid: string, body: string, quote?: string) =>
    req<Comment>(`/api/projects/${id}/scenes/${sid}/comments`, { method: "POST", body: JSON.stringify({ body, quote }) }),
  notes: (id: string) => req<Note[]>(`/api/projects/${id}/notes`),
  saveNote: (id: string, body: Partial<Note>, nid?: string) =>
    nid
      ? req<Note>(`/api/projects/${id}/notes/${nid}`, { method: "PUT", body: JSON.stringify(body) })
      : req<Note>(`/api/projects/${id}/notes`, { method: "POST", body: JSON.stringify(body) }),
  research: (id: string) => req<ResearchDoc[]>(`/api/projects/${id}/research`),
  saveResearch: (id: string, body: Partial<ResearchDoc>) =>
    req<ResearchDoc>(`/api/projects/${id}/research`, { method: "POST", body: JSON.stringify(body) }),
  rules: (id: string) => req<{ rules: WritingRule[]; forbidden: Forbidden[] }>(`/api/projects/${id}/rules`),
  addRule: (id: string, rule_text: string) =>
    req<WritingRule>(`/api/projects/${id}/rules`, { method: "POST", body: JSON.stringify({ rule_text }) }),
  addForbidden: (id: string, phrase: string) =>
    req<Forbidden>(`/api/projects/${id}/forbidden`, { method: "POST", body: JSON.stringify({ phrase }) }),
  deleteForbidden: (id: string, fid: string) =>
    req<{ ok: boolean }>(`/api/projects/${id}/forbidden/${fid}`, { method: "DELETE" }),
  timeline: (id: string) => req<{ events: TimelineEvent[]; stub: boolean; note: string }>(`/api/projects/${id}/timeline`),
  addTimeline: (id: string, body: Partial<TimelineEvent>) =>
    req<TimelineEvent>(`/api/projects/${id}/timeline`, { method: "POST", body: JSON.stringify(body) }),
  generate: (id: string, body: GenerateBody) =>
    req<Job>(`/api/projects/${id}/generate`, { method: "POST", body: JSON.stringify(body) }),
  accept: (id: string, scene_id: string, text: string, job_id?: string) =>
    req<{ scene: Scene; extract_job_id: string }>(`/api/projects/${id}/accept`, {
      method: "POST",
      body: JSON.stringify({ scene_id, text, job_id }),
    }),
  context: (id: string, scene_id: string) =>
    req<ContextPreview>(`/api/projects/${id}/context?scene_id=${encodeURIComponent(scene_id)}`),
  job: (jobId: string) => req<Job>(`/api/jobs/${jobId}`),
  jobs: (projectId?: string) => req<Job[]>(`/api/jobs${projectId ? `?project_id=${projectId}` : ""}`),
  cancelJob: (jobId: string) => req<Job>(`/api/jobs/${jobId}/cancel`, { method: "POST" }),
  pauseJob: (jobId: string) => req<Job>(`/api/jobs/${jobId}/pause`, { method: "POST" }),
  resumeJob: (jobId: string) => req<Job>(`/api/jobs/${jobId}/resume`, { method: "POST" }),
  streamUrl: (jobId: string) => `${BASE}/api/jobs/${jobId}/stream`,
  exportDocxUrl: (id: string) => `${BASE}/api/projects/${id}/export/docx`,
  exportMdUrl: (id: string) => `${BASE}/api/projects/${id}/export/markdown`,
  exportTxtUrl: (id: string) => `${BASE}/api/projects/${id}/export/txt`,
  backup: (id: string) => req<Record<string, unknown>>(`/api/projects/${id}/backup`, { method: "POST" }),
  archive: (id: string) => req<{ path: string }>(`/api/projects/${id}/archive`, { method: "POST" }),
  restoreArchive: (path: string) => req<Record<string, unknown>>("/api/archive/restore", { method: "POST", body: JSON.stringify({ path }) }),
  prompts: () => req<PromptInfo[]>("/api/prompts"),
  getPrompt: (id: string) => req<PromptInfo & { body: string }>(`/api/prompts/${id}`),
  savePrompt: (id: string, body: string) =>
    req<PromptInfo>(`/api/prompts/${id}`, { method: "PUT", body: JSON.stringify({ body }) }),
  setPassword: (id: string, password: string) =>
    req<{ ok: boolean }>(`/api/projects/${id}/password`, { method: "POST", body: JSON.stringify({ password }) }),
  unlock: (id: string, password: string) =>
    req<{ ok: boolean }>(`/api/projects/${id}/unlock`, { method: "POST", body: JSON.stringify({ password }) }),
};

export type Health = { ok: boolean; privacy: string; ollama: OllamaStatus; data_dir: string };
export type OllamaStatus = { connected: boolean; url: string; models: string[]; status: string; error?: string; version?: string };
export type Hardware = {
  cpu_cores: number;
  ram_gb: number;
  disk_free_gb: number;
  gpu_name: string | null;
  vram_gb: number;
  recommended_tier: string;
  recommendation: string;
};
export type Diagnostics = Record<string, unknown>;
export type ModelInfo = { name: string; size?: number; parameter_size?: string; family?: string };
export type Project = {
  id: string;
  slug: string;
  title: string;
  working_title?: string;
  language: string;
  genre?: string;
  word_count: number;
  chapter_count: number;
  password_protected?: number;
  profile?: Record<string, unknown>;
};
export type NewBook = {
  title: string;
  working_title?: string;
  language: string;
  genre?: string;
  secondary_genres: string[];
  target_word_count?: number;
  target_chapters?: number;
  avg_chapter_length?: number;
  pov?: string;
  tense?: string;
  narrative_voice?: string;
  intensity: Record<string, number>;
  core_idea?: string;
};
export type Dashboard = {
  words: number;
  chapters: number;
  characters: number;
  open_threads: number;
  continuity_warnings: number;
  progress_pct: number;
  target_word_count: number;
  rtl: boolean;
  language: string;
  title: string;
};
export type StoryBible = {
  id: string;
  locked_fields: string[];
  [key: string]: unknown;
};
export type Character = {
  id?: string;
  name: string;
  role?: string;
  identity?: string;
  appearance?: string;
  personality?: string;
  psychology?: string;
  story_goal?: string;
  motivation?: string;
  conflict?: string;
  secret?: string;
  arc_beginning?: string;
  arc_middle?: string;
  arc_final?: string;
  voice_speech_length?: number;
  voice_humor?: number;
  voice_sarcasm?: number;
  voice_formality?: number;
  voice_aggression?: number;
  voice_emotional_openness?: number;
  favorite_expressions?: string;
  forbidden_expressions?: string;
  status?: string;
  locked?: number;
};
export type Relationship = {
  id: string;
  from_character_id: string;
  to_character_id: string;
  label?: string;
  trust: number;
  attraction: number;
  conflict: number;
  respect: number;
  fear: number;
  intimacy: number;
  notes?: string;
  locked?: number;
};
export type Location = { id: string; name: string; description?: string; region?: string; notes?: string };
export type StoryObject = { id: string; name: string; description?: string; current_location_id?: string; owner_character_id?: string; status?: string };
export type Secret = { id: string; title: string; content?: string; revealed: number; known_by: string[]; locked?: number };
export type PlotThread = { id: string; title: string; description?: string; status: string };
export type Tree = { acts: Act[]; chapters: Chapter[]; scenes: Scene[] };
export type Act = { id: string; number: number; title: string; purpose?: string };
export type Chapter = {
  id: string;
  act_id?: string;
  number: number;
  title: string;
  purpose?: string;
  change_summary?: string;
  conflict?: string;
  outcome?: string;
  momentum?: string;
  status: string;
  word_count: number;
  target_words?: number;
  pov_character_id?: string;
};
export type Scene = {
  id: string;
  chapter_id: string;
  number: number;
  title?: string;
  content?: string;
  purpose?: string;
  conflict?: string;
  emotion?: string;
  hook?: string;
  narrative_function?: string;
  target_words?: number;
  plan_notes?: string;
  status: string;
  word_count: number;
  pov_character_id?: string;
  location_id?: string;
  involved_character_ids?: string[];
};
export type SceneVersion = { id: string; version_number: number; source: string; note?: string; created_at: string; chars?: number };
export type Comment = { id: string; quote?: string; body: string; created_at: string };
export type Note = { id?: string; title: string; body?: string; kind?: string; private?: number };
export type ResearchDoc = { id?: string; title: string; body?: string; source?: string };
export type WritingRule = { id: string; rule_text: string; kind: string };
export type Forbidden = { id: string; phrase: string };
export type TimelineEvent = { id?: string; title?: string; description?: string; story_day?: number };
export type Job = {
  id: string;
  job_type: string;
  status: string;
  streamed_text: string;
  result: Record<string, unknown>;
  error?: string | null;
  model_name?: string | null;
  context_tokens: number;
};
export type ContextPreview = {
  tokens_used: number;
  token_budget: number;
  parts: Record<string, number>;
  slots: Record<string, string>;
  retrieved: unknown[];
  private_notes_excluded: boolean;
};
export type GenerateBody = {
  job_type: string;
  scene_id?: string;
  chapter_id?: string;
  instruction?: string;
  selection?: string;
  action?: string;
  core_idea?: string;
  language?: string;
};
export type PromptInfo = { id: string; version: number; role: string; path?: string; body?: string };
