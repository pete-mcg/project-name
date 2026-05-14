-- 0001_create_schema_bootstrap
CREATE TABLE schema_bootstrap (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    applied_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
INSERT INTO schema_bootstrap (id) VALUES (1);
