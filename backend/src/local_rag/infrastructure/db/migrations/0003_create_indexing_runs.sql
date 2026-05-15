CREATE TABLE indexing_runs (
    id TEXT PRIMARY KEY NOT NULL,
    started_at TEXT NOT NULL,
    finished_at TEXT,
    status TEXT NOT NULL CHECK (status IN ('running', 'succeeded', 'failed')),
    total INTEGER NOT NULL DEFAULT 0,
    processed INTEGER NOT NULL DEFAULT 0,
    skipped INTEGER NOT NULL DEFAULT 0,
    failed INTEGER NOT NULL DEFAULT 0,
    error_reason TEXT
);

CREATE TABLE indexing_run_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id TEXT NOT NULL,
    path TEXT NOT NULL,
    outcome TEXT NOT NULL CHECK (outcome IN ('indexed', 'skipped', 'failed', 'folder_missing')),
    reason TEXT,
    FOREIGN KEY (run_id) REFERENCES indexing_runs(id)
);

CREATE INDEX idx_indexing_run_items_run_id ON indexing_run_items(run_id);
