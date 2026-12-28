import json
import sqlite3
import tempfile
from pathlib import Path
from unittest.mock import patch

import buddy_admin

TEST_PASSWORD = "LocalTestOnly-2026!"

with tempfile.TemporaryDirectory() as folder:
    buddy_admin.DB_PATH = Path(folder) / "test.sqlite3"
    buddy_admin.ADMIN_FILE = Path(folder) / "test_admin.json"

    conn = sqlite3.connect(buddy_admin.DB_PATH)
    try:
        conn.execute("""
            CREATE TABLE buddy_registry (
                buddy_id TEXT PRIMARY KEY,
                name TEXT NOT NULL UNIQUE,
                specialty TEXT NOT NULL,
                system_prompt TEXT NOT NULL,
                port INTEGER UNIQUE,
                status TEXT NOT NULL DEFAULT 'pending_approval',
                created_at TEXT NOT NULL,
                approved_at TEXT,
                approved_by TEXT
            )
        """)

        conn.executemany("""
            INSERT INTO buddy_registry
            (buddy_id, name, specialty, system_prompt, port,
             status, created_at)
            VALUES (?, ?, ?, ?, ?, 'pending_approval', ?)
        """, [
            ("test-approve", "Test Approver", "Testing", "Test prompt", 5010, "TEST"),
            ("test-reject", "Test Rejecter", "Testing", "Test prompt", 5011, "TEST"),
        ])
        conn.commit()
    finally:
        conn.close()

    salt, password_hash = buddy_admin.hash_password(TEST_PASSWORD)

    buddy_admin.ADMIN_FILE.write_text(
        json.dumps({"salt": salt, "password_hash": password_hash}),
        encoding="utf-8"
    )

    with patch("buddy_admin.getpass.getpass", return_value=TEST_PASSWORD):
        buddy_admin.approve_buddy("test-approve")

    with patch("buddy_admin.getpass.getpass", return_value=TEST_PASSWORD):
        buddy_admin.reject_buddy("test-reject")

    conn = sqlite3.connect(buddy_admin.DB_PATH)
    try:
        results = conn.execute(
            "SELECT buddy_id, status FROM buddy_registry ORDER BY buddy_id"
        ).fetchall()
    finally:
        conn.close()

    print("Test results:")
    for result in results:
        print(result)

    assert results == [
        ("test-approve", "approved"),
        ("test-reject", "rejected"),
    ]

    print("ALL ADMINISTRATOR TESTS PASSED.")