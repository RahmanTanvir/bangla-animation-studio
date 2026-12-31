-- Autonomous Bangla YouTube Animation Studio — SQLite Ledger Schema
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS episodes (
    episode_id TEXT PRIMARY KEY,
    series_name TEXT,
    episode_number INTEGER,
    title_bn TEXT NOT NULL,
    title_en TEXT,
    theme TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN (
        'RESEARCH', 'SCRIPTING', 'ASSET_PREP', 'VOICE_GEN',
        'ANIMATION', 'RENDERING', 'QA_PENDING', 'QA_FAILED',
        'AWAITING_APPROVAL', 'APPROVED', 'PUBLISHED', 'ARCHIVED'
    )),
    target_duration_sec INTEGER NOT NULL DEFAULT 360,
    actual_duration_sec REAL,
    manifest_path TEXT,
    final_video_path TEXT,
    final_video_sha256 TEXT,
    thumbnail_path TEXT,
    thumbnail_sha256 TEXT,
    metadata_sha256 TEXT,
    youtube_video_id TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS assets (
    asset_id TEXT PRIMARY KEY,
    asset_type TEXT NOT NULL CHECK (asset_type IN (
        'CHARACTER_RIG', 'ENVIRONMENT', 'PROP', 'BGM', 'SFX', 'VOICE_PROFILE', 'FONT'
    )),
    name TEXT NOT NULL,
    file_path TEXT NOT NULL,
    license TEXT NOT NULL,
    origin TEXT NOT NULL, -- e.g. 'ORIGINAL_SVG', 'NANO_BANANA', 'CC0_FREESOUND'
    sha256 TEXT NOT NULL,
    reuse_count INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS qa_runs (
    qa_id INTEGER PRIMARY KEY AUTOINCREMENT,
    episode_id TEXT NOT NULL REFERENCES episodes(episode_id) ON DELETE CASCADE,
    video_sha256 TEXT NOT NULL,
    passed INTEGER NOT NULL CHECK (passed IN (0, 1)),
    lufs_integrated REAL,
    true_peak_db REAL,
    lip_sync_offset_ms REAL,
    subtitle_sync_score REAL,
    visual_defect_count INTEGER DEFAULT 0,
    policy_check_passed INTEGER NOT NULL CHECK (policy_check_passed IN (0, 1)),
    synthetic_disclosure_required INTEGER NOT NULL DEFAULT 1,
    notes TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS approvals (
    approval_id INTEGER PRIMARY KEY AUTOINCREMENT,
    episode_id TEXT NOT NULL REFERENCES episodes(episode_id) ON DELETE CASCADE,
    video_sha256 TEXT NOT NULL,
    thumbnail_sha256 TEXT NOT NULL,
    metadata_sha256 TEXT NOT NULL,
    decision TEXT NOT NULL CHECK (decision IN ('PENDING', 'APPROVED', 'REJECTED', 'REVOKED')),
    reviewer TEXT NOT NULL DEFAULT 'owner',
    comments TEXT,
    decided_at TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS cost_ledger (
    entry_id INTEGER PRIMARY KEY AUTOINCREMENT,
    episode_id TEXT REFERENCES episodes(episode_id) ON DELETE SET NULL,
    provider TEXT NOT NULL,
    service TEXT NOT NULL,
    units REAL NOT NULL DEFAULT 0,
    unit_type TEXT NOT NULL,
    estimated_cost_usd REAL NOT NULL DEFAULT 0.0,
    quota_bucket TEXT NOT NULL, -- e.g. 'FREE_TIER', 'AI_PRO_FLOW_CREDITS', 'GITHUB_ACTIONS_FREE'
    recorded_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS channel_analytics (
    snapshot_id INTEGER PRIMARY KEY AUTOINCREMENT,
    episode_id TEXT NOT NULL REFERENCES episodes(episode_id) ON DELETE CASCADE,
    hours_since_publish INTEGER NOT NULL,
    views INTEGER DEFAULT 0,
    impressions INTEGER DEFAULT 0,
    ctr_percent REAL,
    avg_view_duration_sec REAL,
    avg_percent_viewed REAL,
    likes INTEGER DEFAULT 0,
    comments INTEGER DEFAULT 0,
    subscribers_gained INTEGER DEFAULT 0,
    estimated_revenue_usd REAL,
    recorded_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS experiments (
    experiment_id INTEGER PRIMARY KEY AUTOINCREMENT,
    hypothesis TEXT NOT NULL,
    variable_tested TEXT NOT NULL, -- e.g. 'HOOK_STYLE', 'THUMBNAIL_CONTRAST', 'VOICE_PACING'
    control_episode_id TEXT REFERENCES episodes(episode_id),
    variant_episode_id TEXT REFERENCES episodes(episode_id),
    outcome TEXT,
    decision TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
