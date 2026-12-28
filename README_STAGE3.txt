OPERATION DIGITAL BUDDY — STAGE 3
==================================

This is a local-only Stage 3 upgrade for the existing TERMINATOR / BUDDY TWO A2A prototype.

WHAT IS NEW
-----------
1. Shared SQLite workspace: both agents read approved project notes.
2. Code-review handoff: TERMINATOR passes the original assignment/code and its first-pass analysis to BUDDY TWO.
3. Evidence discipline: prompts require a distinction between supplied/verified facts, assumptions, recommendations, and unknowns.
4. Shared task history: assignments, first-pass analysis, peer review, final response, and delegation status are recorded.
5. Human approval boundary: the agents do not edit project files, execute supplied code, or contact external systems. They only return recommendations. A human must make any change.

IMPORTANT
---------
- This is a local prototype, not connected to Alaska DPA systems or agents.
- Do not enter real beneficiary information, credentials, or confidential data.
- A model can still make mistakes. Evidence labels are instructions, not a guarantee.
- "Verified from supplied material" is not the same as independently verified against an authoritative source.
- The SQLite workspace is local to this project folder.

INSTALL
-------
1. Stop both Stage 2 server windows with Ctrl+C.
2. Copy server_stage3.py and workspace_admin.py into:
   D:\Terminator_A2A
3. Keep server_stage2.py and server_stage1_backup.py. Do not delete them.
4. In a PowerShell window:

   Set-Location D:\Terminator_A2A
   .\.venv\Scripts\python.exe -m py_compile .\server_stage3.py .\workspace_admin.py

5. If compilation succeeds, start Buddy Two in its own PowerShell window:

   Set-Location D:\Terminator_A2A
   .\.venv\Scripts\python.exe .\server_stage3.py --agent buddy_two

6. Start Terminator in a second PowerShell window:

   Set-Location D:\Terminator_A2A
   .\.venv\Scripts\python.exe .\server_stage3.py --agent terminator

7. Use the existing delegate_test.py client. It should point to TERMINATOR at:
   http://127.0.0.1:5001

MANAGE APPROVED SHARED NOTES
----------------------------
Start either Stage 3 server once to create the workspace database, then use another PowerShell window.

Add a note (example):
   .\.venv\Scripts\python.exe .\workspace_admin.py add-note --category project --title "Project boundary" --content "This is a local demonstration. No DPA internal systems are connected."

List notes:
   .\.venv\Scripts\python.exe .\workspace_admin.py list-notes

Show recent task history:
   .\.venv\Scripts\python.exe .\workspace_admin.py history

Show a particular task row:
   .\.venv\Scripts\python.exe .\workspace_admin.py show-task --id 1

The note tool is a local operator/admin action. Agents cannot add or approve memory themselves.

DATABASE
--------
workspace\database\shared_workspace.sqlite3

The existing per-agent Stage 2 databases are not deleted or migrated. Stage 3 creates a separate shared database.

ROLLBACK
--------
Stop Stage 3 servers with Ctrl+C. To return to Stage 2, run the original server_stage2.py with the same --agent arguments. The Stage 3 files and database can remain in place.
