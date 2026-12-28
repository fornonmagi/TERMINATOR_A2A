from pathlib import Path
import os

# PROJECT ROOT
PROJECT_ROOT = Path(__file__).resolve().parent
ROOT = PROJECT_ROOT

# UNIFIED WORKSPACE
WORKSPACE_DIR = PROJECT_ROOT / "workspace"

# WORKSPACE DIRECTORIES
DB_DIR = WORKSPACE_DIR / "database"
MEMORY_DIR = WORKSPACE_DIR / "memory"
LOGS_DIR = WORKSPACE_DIR / "logs"
BACKUP_DIR = WORKSPACE_DIR / "backups"

# DATABASE LOCATIONS
SHARED_DB = DB_DIR / "shared_workspace.sqlite3"

TERMINATOR_TASKS_DB = DB_DIR / "terminator_tasks.sqlite3"
BUDDY_TWO_TASKS_DB = DB_DIR / "buddy_two_tasks.sqlite3"

BUDDY_WORKLOAD_DB = Path(
    os.environ.get(
        "BUDDY_WORKLOAD_DB",
        str(DB_DIR / "buddy_workload.sqlite3"),
    )
)

BUDDY_WORKLOAD_HISTORY_DB = (
    DB_DIR / "buddy_workload_history.sqlite3"
)

# EXPLICIT DIRECTORY CREATION
def ensure_workspace_directories():
    for directory in (
        DB_DIR,
        MEMORY_DIR,
        LOGS_DIR,
        BACKUP_DIR,
    ):
        directory.mkdir(parents=True, exist_ok=True)