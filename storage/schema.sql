PRAGMA journal_mode=WAL;
PRAGMA foreign_keys=ON;

CREATE TABLE IF NOT EXISTS readings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    reading_id TEXT NOT NULL UNIQUE,
    source_key TEXT NOT NULL UNIQUE,
    status TEXT NOT NULL,
    platform TEXT NOT NULL,
    bot_id TEXT NOT NULL,
    message_id TEXT NOT NULL,
    result_message_id TEXT,
    chat_type TEXT NOT NULL,
    group_id TEXT,
    user_id TEXT NOT NULL,
    user_name TEXT NOT NULL,
    question TEXT NOT NULL,
    cast_timestamp INTEGER NOT NULL,
    cast_time_text TEXT NOT NULL,
    faces_json TEXT NOT NULL DEFAULT '[]',
    chart_json TEXT NOT NULL DEFAULT '{}',
    interpretation_json TEXT,
    followup_count INTEGER NOT NULL DEFAULT 0,
    created_at INTEGER NOT NULL,
    updated_at INTEGER NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_readings_result_message_id
ON readings(result_message_id);

CREATE TABLE IF NOT EXISTS processed_events (
    source_key TEXT PRIMARY KEY,
    kind TEXT NOT NULL,
    reading_id TEXT,
    status TEXT NOT NULL,
    created_at INTEGER NOT NULL,
    updated_at INTEGER NOT NULL
);

