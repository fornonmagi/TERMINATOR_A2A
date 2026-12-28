from __future__ import annotations

import argparse
import re
import sqlite3
import workspace_config as workspace
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DB = workspace.SHARED_DB
NOTE_BLOCK_PATTERNS = {
    "possible SSN": re.compile(r"\b\d{3}-\d{2}-\d{4}\b"),
    "email address": re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.IGNORECASE),
    "possible phone number": re.compile(r"(?<!\d)(?:\+?1[ .-]?)?\(?\d{3}\)?[ .-]\d{3}[ .-]\d{4}(?!\d)"),
}


def connect():
    if not DB.exists():
        raise SystemExit("Workspace database not found. Start a Stage 3 agent once first.")
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn


def add_note(args):
    combined = args.title + "\n" + args.content
    hits = [label for label, pattern in NOTE_BLOCK_PATTERNS.items() if pattern.search(combined)]
    if hits:
        raise SystemExit(
            "Note not saved: possible personal identifier detected (" + ", ".join(hits) +
            "). Remove personal data and use fictional examples. This is a best-effort screen, not a complete PII detector."
        )
    with connect() as conn:
        cur = conn.execute(
            """INSERT INTO memory (category, title, content, source, approved, created_at)
               VALUES (?, ?, ?, ?, 1, datetime('now'))""",
            (args.category, args.title, args.content, args.source),
        )
        print(f"Saved approved note #{cur.lastrowid} to shared project memory.")


def list_notes(_args):
    with connect() as conn:
        rows = conn.execute(
            "SELECT id, category, title, source, created_at FROM memory WHERE approved=1 ORDER BY id DESC"
        ).fetchall()
    if not rows:
        print("No approved notes yet.")
        return
    for row in rows:
        print(f"#{row['id']} [{row['category']}] {row['title']} | {row['source']} | {row['created_at']}")


def history(args):
    with connect() as conn:
        rows = conn.execute(
            """SELECT id, task_id, agent, prompt, delegation_status, created_at
               FROM tasks ORDER BY id DESC LIMIT ?""",
            (args.limit,),
        ).fetchall()
    if not rows:
        print("No task history yet.")
        return
    for row in rows:
        prompt = row["prompt"].replace("\n", " ")
        print(f"\n#{row['id']} | {row['created_at']} | {row['agent']} | task {row['task_id']}")
        print(f"Delegation: {row['delegation_status'] or 'not recorded'}")
        print(f"Assignment: {prompt[:500]}")


def show_task(args):
    with connect() as conn:
        row = conn.execute(
            "SELECT * FROM tasks WHERE id=?", (args.id,)
        ).fetchone()
        reviews = conn.execute(
            "SELECT reviewer, review_text, created_at FROM review_records WHERE task_id=? ORDER BY id",
            (row["task_id"],) if row else ("",),
        ).fetchall()
    if not row:
        raise SystemExit(f"No task record with database row #{args.id}.")
    print(f"Task #{row['id']} | {row['agent']} | {row['created_at']}")
    print("\nASSIGNMENT\n", row["prompt"])
    if row["initial_analysis"]:
        print("\nTERMINATOR FIRST PASS\n", row["initial_analysis"])
    if "reviewer_input" in row.keys() and row["reviewer_input"]:
        print("\nEXACT A2A REVIEWER INPUT (TERMINATOR FIRST PASS WITHHELD)\n", row["reviewer_input"])
    for review in reviews:
        print(f"\n{review['reviewer']} REVIEW ({review['created_at']})\n{review['review_text']}")
    if "comparison_status" in row.keys() and row["comparison_status"]:
        print("\nCOMPARISON VALIDATION STATUS\n", row["comparison_status"])
    if "comparison" in row.keys() and row["comparison"]:
        print("\nSTRUCTURAL COMPARISON AUDIT\n", row["comparison"])
    if row["final_response"]:
        print("\nPYTHON-GENERATED EVIDENCE REPORT\n", row["final_response"])
    print("\nDELEGATION STATUS\n", row["delegation_status"])


def main():
    parser = argparse.ArgumentParser(description="Manage TERMINATOR / BUDDY TWO Stage 3.4 shared workspace.")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("add-note", help="Add a human-approved shared project note.")
    p.add_argument("--category", required=True, help="e.g. project, decision, constraint, reference")
    p.add_argument("--title", required=True)
    p.add_argument("--content", required=True)
    p.add_argument("--source", default="user-approved")
    p.set_defaults(func=add_note)

    p = sub.add_parser("list-notes", help="List approved shared notes.")
    p.set_defaults(func=list_notes)

    p = sub.add_parser("history", help="Show recent task history.")
    p.add_argument("--limit", type=int, default=15)
    p.set_defaults(func=history)

    p = sub.add_parser("show-task", help="Show a task, review, and final response.")
    p.add_argument("--id", type=int, required=True)
    p.set_defaults(func=show_task)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
