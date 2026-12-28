from __future__ import annotations

import argparse
import getpass
import hashlib
import hmac
import json
import os
import secrets
import sqlite3
import workspace_config as workspace
from pathlib import Path

DB_PATH = workspace.SHARED_DB
ADMIN_FILE = Path(__file__).with_name("buddy_admin_auth.json")

def hash_password(password: str, salt: bytes | None = None) -> tuple[str, str]:
    if len(password) < 12:
        raise ValueError("Administrator password must be at least 12 characters.")

    salt = salt or secrets.token_bytes(32)
    password_hash = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, 600_000
    )
    return salt.hex(), password_hash.hex()


def setup_admin() -> None:
    if ADMIN_FILE.exists():
        raise RuntimeError("Administrator credentials already exist.")

    password = getpass.getpass("Create administrator password: ")
    confirmation = getpass.getpass("Confirm administrator password: ")

    if not hmac.compare_digest(password, confirmation):
        raise ValueError("Passwords do not match.")

    salt, password_hash = hash_password(password)

    ADMIN_FILE.write_text(
        json.dumps({"salt": salt, "password_hash": password_hash}),
        encoding="utf-8",
    )
    try:
        os.chmod(ADMIN_FILE, 0o600)
    except OSError:
        pass

    print("Administrator credentials created.")


def verify_admin() -> bool:
    if not ADMIN_FILE.exists():
        raise RuntimeError("Run administrator setup first.")

    try:
        credentials = json.loads(ADMIN_FILE.read_text(encoding="utf-8"))
        salt = bytes.fromhex(credentials["salt"])
        stored_hash = credentials["password_hash"]

        if len(salt) != 32 or len(stored_hash) != 64:
            raise ValueError("Invalid administrator credentials file.")

    except (json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
        raise RuntimeError("Administrator credentials file is invalid.") from exc

    password = getpass.getpass("Administrator password: ")

    if len(password) < 12:
        return False

    candidate = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, 600_000
    ).hex()

    return hmac.compare_digest(candidate, stored_hash)

def approve_buddy(buddy_id: str) -> None:
    if not verify_admin():
        raise PermissionError("Administrator authentication failed.")

    conn = sqlite3.connect(DB_PATH, timeout=30)
    try:
        result = conn.execute(
            """
            UPDATE buddy_registry
            SET status = 'approved',
                approved_at = datetime('now'),
                approved_by = 'LOCAL_ADMIN'
            WHERE buddy_id = ?
              AND status = 'pending_approval'
            """,
            (buddy_id,),
        )

        if result.rowcount != 1:
            raise ValueError("Buddy not found or not awaiting approval.")

        conn.commit()
    finally:
        conn.close()

    print("Buddy approved successfully.")


def reject_buddy(buddy_id: str) -> None:
    if not verify_admin():
        raise PermissionError("Administrator authentication failed.")

    conn = sqlite3.connect(DB_PATH, timeout=30)
    try:
        result = conn.execute(
            """
            UPDATE buddy_registry
            SET status = 'rejected'
            WHERE buddy_id = ?
              AND status = 'pending_approval'
            """,
            (buddy_id,),
        )

        if result.rowcount != 1:
            raise ValueError("Buddy not found or not awaiting approval.")

        conn.commit()
    finally:
        conn.close()

    print("Buddy rejected successfully.")

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Operation Digital Buddy Administrator"
    )
    commands = parser.add_subparsers(dest="command", required=True)

    commands.add_parser("setup", help="Create administrator credentials")
    commands.add_parser("list", help="List registered buddies")

    approve_parser = commands.add_parser(
        "approve", help="Approve a pending buddy"
    )
    approve_parser.add_argument("buddy_id")

    reject_parser = commands.add_parser(
        "reject", help="Reject a pending buddy"
    )
    reject_parser.add_argument("buddy_id")

    args = parser.parse_args()

    if args.command == "setup":
        setup_admin()
    elif args.command == "approve":
        approve_buddy(args.buddy_id)
    elif args.command == "reject":
        reject_buddy(args.buddy_id)
    elif args.command == "list":
        if not verify_admin():
            raise PermissionError("Administrator authentication failed.")

        with sqlite3.connect(DB_PATH) as conn:
            for row in conn.execute(
                "SELECT buddy_id, name, specialty, status FROM buddy_registry ORDER BY name"
            ):
                print(" | ".join(str(value) for value in row))

if __name__ == "__main__":
    main()