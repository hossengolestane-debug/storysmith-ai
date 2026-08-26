-- Per-novel project database. Designed so Phase 2 entities already have tables.

CREATE TABLE IF NOT EXISTS meta (
    key TEXT PRIMARY KEY,
    value TEXT
);

CREATE TABLE IF NOT EXISTS project_profile (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    working_title TEXT,
    language TEXT NOT NULL DEFAULT 'en',
    genre TEXT,
    secondary_genres TEXT,
    target_word_count INTEGER,
    target_chapters INTEGER,
    avg_chapter_length INTEGER,
    pov TEXT,
    tense TEXT,
    narrative_voice TEXT,
    intensity TEXT,
    core_idea TEXT,
    password_hash TEXT,
    encryption_salt TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS story_bibles (
    id TEXT PRIMARY KEY,
    premise TEXT,
    genre TEXT,
    themes TEXT,
    central_conflict TEXT,
    emotional_core TEXT,
    romantic_arc TEXT,
    mystery_arc TEXT,
    main_question TEXT,
    story_promise TEXT,
    tone TEXT,
    narrative_style TEXT,
    ending_direction TEXT,
    major_twists TEXT,
    inviolable_rules TEXT,
    locked_fields TEXT,
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS characters (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    role TEXT,
    identity TEXT,
    appearance TEXT,
    personality TEXT,
    psychology TEXT,
    story_goal TEXT,
    motivation TEXT,
    conflict TEXT,
    secret TEXT,
    arc_beginning TEXT,
    arc_middle TEXT,
    arc_final TEXT,
    voice_speech_length INTEGER DEFAULT 5,
    voice_humor INTEGER DEFAULT 5,
    voice_sarcasm INTEGER DEFAULT 5,
    voice_formality INTEGER DEFAULT 5,
    voice_aggression INTEGER DEFAULT 3,
    voice_emotional_openness INTEGER DEFAULT 5,
    favorite_expressions TEXT,
    forbidden_expressions TEXT,
    status TEXT NOT NULL DEFAULT 'alive',
    knowledge_notes TEXT,
    locked INTEGER NOT NULL DEFAULT 0,
    sort_order INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS character_traits (
    id TEXT PRIMARY KEY,
    character_id TEXT NOT NULL,
    trait_type TEXT,
    label TEXT NOT NULL,
    value TEXT,
    FOREIGN KEY (character_id) REFERENCES characters(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS character_arcs (
    id TEXT PRIMARY KEY,
    character_id TEXT NOT NULL,
    stage TEXT NOT NULL,
    summary TEXT,
    FOREIGN KEY (character_id) REFERENCES characters(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS relationships (
    id TEXT PRIMARY KEY,
    from_character_id TEXT NOT NULL,
    to_character_id TEXT NOT NULL,
    label TEXT,
    trust INTEGER NOT NULL DEFAULT 50,
    attraction INTEGER NOT NULL DEFAULT 0,
    conflict INTEGER NOT NULL DEFAULT 0,
    respect INTEGER NOT NULL DEFAULT 50,
    fear INTEGER NOT NULL DEFAULT 0,
    intimacy INTEGER NOT NULL DEFAULT 0,
    notes TEXT,
    locked INTEGER NOT NULL DEFAULT 0,
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (from_character_id) REFERENCES characters(id) ON DELETE CASCADE,
    FOREIGN KEY (to_character_id) REFERENCES characters(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS relationship_events (
    id TEXT PRIMARY KEY,
    relationship_id TEXT NOT NULL,
    chapter_id TEXT,
    scene_id TEXT,
    summary TEXT,
    trust_delta INTEGER DEFAULT 0,
    attraction_delta INTEGER DEFAULT 0,
    conflict_delta INTEGER DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (relationship_id) REFERENCES relationships(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS locations (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    description TEXT,
    region TEXT,
    notes TEXT,
    locked INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS objects (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    description TEXT,
    current_location_id TEXT,
    owner_character_id TEXT,
    status TEXT DEFAULT 'present',
    locked INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (current_location_id) REFERENCES locations(id) ON DELETE SET NULL,
    FOREIGN KEY (owner_character_id) REFERENCES characters(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS secrets (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    content TEXT,
    revealed INTEGER NOT NULL DEFAULT 0,
    revealed_chapter_id TEXT,
    revealed_scene_id TEXT,
    known_by TEXT,
    importance INTEGER NOT NULL DEFAULT 7,
    locked INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS plot_threads (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    description TEXT,
    status TEXT NOT NULL DEFAULT 'open',
    planted_chapter_id TEXT,
    payoff_chapter_id TEXT,
    importance INTEGER NOT NULL DEFAULT 5,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS foreshadowing (
    id TEXT PRIMARY KEY,
    description TEXT,
    planted_scene_id TEXT,
    payoff_scene_id TEXT,
    status TEXT NOT NULL DEFAULT 'planted',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS acts (
    id TEXT PRIMARY KEY,
    number INTEGER NOT NULL,
    title TEXT,
    purpose TEXT,
    sort_order INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS chapters (
    id TEXT PRIMARY KEY,
    act_id TEXT,
    number INTEGER NOT NULL,
    title TEXT NOT NULL,
    purpose TEXT,
    change_summary TEXT,
    conflict TEXT,
    outcome TEXT,
    momentum TEXT,
    pov_character_id TEXT,
    status TEXT NOT NULL DEFAULT 'planned',
    word_count INTEGER NOT NULL DEFAULT 0,
    target_words INTEGER,
    sort_order INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (act_id) REFERENCES acts(id) ON DELETE SET NULL,
    FOREIGN KEY (pov_character_id) REFERENCES characters(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS scenes (
    id TEXT PRIMARY KEY,
    chapter_id TEXT NOT NULL,
    number INTEGER NOT NULL,
    title TEXT,
    pov_character_id TEXT,
    location_id TEXT,
    purpose TEXT,
    conflict TEXT,
    emotion TEXT,
    hook TEXT,
    narrative_function TEXT,
    target_words INTEGER,
    content TEXT,
    plan_notes TEXT,
    status TEXT NOT NULL DEFAULT 'planned',
    word_count INTEGER NOT NULL DEFAULT 0,
    involved_character_ids TEXT,
    sort_order INTEGER NOT NULL DEFAULT 0,
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (chapter_id) REFERENCES chapters(id) ON DELETE CASCADE,
    FOREIGN KEY (pov_character_id) REFERENCES characters(id) ON DELETE SET NULL,
    FOREIGN KEY (location_id) REFERENCES locations(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS scene_versions (
    id TEXT PRIMARY KEY,
    scene_id TEXT NOT NULL,
    version_number INTEGER NOT NULL,
    content TEXT,
    source TEXT NOT NULL,
    note TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (scene_id) REFERENCES scenes(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS editor_comments (
    id TEXT PRIMARY KEY,
    scene_id TEXT NOT NULL,
    quote TEXT,
    body TEXT NOT NULL,
    resolved INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (scene_id) REFERENCES scenes(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS notes (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    body TEXT,
    kind TEXT NOT NULL DEFAULT 'note',
    private INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS research_documents (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    body TEXT,
    source TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS memories (
    id TEXT PRIMARY KEY,
    memory_type TEXT NOT NULL,
    content TEXT NOT NULL,
    structured_json TEXT,
    importance INTEGER NOT NULL DEFAULT 5,
    is_permanent INTEGER NOT NULL DEFAULT 0,
    store TEXT NOT NULL DEFAULT 'canon',
    source_scene_id TEXT,
    source_chapter_id TEXT,
    related_character_id TEXT,
    related_location_id TEXT,
    related_object_id TEXT,
    related_secret_id TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS embeddings (
    id TEXT PRIMARY KEY,
    memory_id TEXT,
    chunk_text TEXT NOT NULL,
    vector BLOB,
    dims INTEGER,
    model TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (memory_id) REFERENCES memories(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS timeline_events (
    id TEXT PRIMARY KEY,
    title TEXT,
    description TEXT,
    story_day INTEGER,
    location_id TEXT,
    character_ids TEXT,
    scene_id TEXT,
    chapter_id TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS generation_jobs (
    id TEXT PRIMARY KEY,
    job_type TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'queued',
    payload_json TEXT,
    result_json TEXT,
    error TEXT,
    streamed_text TEXT,
    context_tokens INTEGER,
    model_name TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    started_at TEXT,
    finished_at TEXT
);

CREATE TABLE IF NOT EXISTS continuity_issues (
    id TEXT PRIMARY KEY,
    chapter_id TEXT,
    scene_id TEXT,
    job_id TEXT,
    severity TEXT NOT NULL DEFAULT 'warning',
    category TEXT NOT NULL,
    message TEXT NOT NULL,
    details_json TEXT,
    resolved INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS quality_reports (
    id TEXT PRIMARY KEY,
    chapter_id TEXT,
    scene_id TEXT,
    scores_json TEXT,
    notes TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS style_profiles (
    id TEXT PRIMARY KEY,
    name TEXT,
    pov TEXT,
    dialogue_density REAL,
    pacing TEXT,
    description_density REAL,
    notes TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS writing_rules (
    id TEXT PRIMARY KEY,
    rule_text TEXT NOT NULL,
    kind TEXT NOT NULL DEFAULT 'style',
    enabled INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS forbidden_phrases (
    id TEXT PRIMARY KEY,
    phrase TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS recovery_journal (
    id TEXT PRIMARY KEY,
    scene_id TEXT NOT NULL,
    content TEXT,
    saved_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS ai_model_overrides (
    role TEXT PRIMARY KEY,
    model_name TEXT
);

CREATE INDEX IF NOT EXISTS idx_scenes_chapter ON scenes(chapter_id, sort_order);
CREATE INDEX IF NOT EXISTS idx_chapters_number ON chapters(number);
CREATE INDEX IF NOT EXISTS idx_memories_type ON memories(memory_type, store);
CREATE INDEX IF NOT EXISTS idx_jobs_status ON generation_jobs(status, created_at);
CREATE INDEX IF NOT EXISTS idx_continuity_open ON continuity_issues(resolved, created_at);
CREATE INDEX IF NOT EXISTS idx_versions_scene ON scene_versions(scene_id, version_number);
