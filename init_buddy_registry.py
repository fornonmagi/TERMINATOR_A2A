import sqlite3
import workspace_config as workspace

DB_PATH = workspace.SHARED_DB

SQL = """
CREATE TABLE IF NOT EXISTS buddy_registry (
    buddy_id TEXT PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    specialty TEXT NOT NULL,
    system_prompt TEXT NOT NULL,
    port INTEGER UNIQUE CHECK (
        port IS NULL OR port BETWEEN 5010 AND 5019
    ),
    status TEXT NOT NULL DEFAULT 'pending_approval'
        CHECK (
            status IN (
                'pending_approval',
                'approved',
                'active',
                'inactive',
                'rejected'
            )
        ),
    created_at TEXT NOT NULL,
    approved_at TEXT,
    approved_by TEXT
);
"""

with sqlite3.connect(DB_PATH) as connection:
    connection.execute(SQL)

print("Buddy registry initialized successfully.")