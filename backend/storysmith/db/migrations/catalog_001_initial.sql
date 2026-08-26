-- App-level catalog: library index, global settings, model roles.

CREATE TABLE IF NOT EXISTS projects (
    id TEXT PRIMARY KEY,
    slug TEXT NOT NULL UNIQUE,
    title TEXT NOT NULL,
    working_title TEXT,
    language TEXT NOT NULL DEFAULT 'en',
    genre TEXT,
    secondary_genres TEXT,
    word_count INTEGER NOT NULL DEFAULT 0,
    chapter_count INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'draft',
    password_protected INTEGER NOT NULL DEFAULT 0,
    last_opened_at TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS app_settings (
    key TEXT PRIMARY KEY,
    value TEXT
);

CREATE TABLE IF NOT EXISTS ai_model_assignments (
    role TEXT PRIMARY KEY,
    model_name TEXT,
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS backups (
    id TEXT PRIMARY KEY,
    project_id TEXT,
    path TEXT NOT NULL,
    kind TEXT NOT NULL,
    checksum TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

INSERT OR IGNORE INTO ai_model_assignments (role, model_name) VALUES
    ('planning', NULL),
    ('writing', NULL),
    ('editing', NULL),
    ('continuity', NULL),
    ('dialogue', NULL),
    ('summarization', NULL),
    ('embedding', NULL);

INSERT OR IGNORE INTO app_settings (key, value) VALUES
    ('ollama_url', 'http://127.0.0.1:11434'),
    ('theme', 'midnight'),
    ('ui_language', 'en'),
    ('debug_mode', '0'),
    ('auto_backup_hours', '6'),
    ('persian_style', 'mixed'),
    ('default_context_tokens', '32000');
