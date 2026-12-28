![Operation: Terminator — AI Deployment. The Terminator descends on a chain into the pit of broken software, bureaucracy, and ancient COBOL code — the system repair begins.](operation-terminator-poster.png)

# TERMINATOR / Operation Digital Buddy

A local-only prototype of two AI agents that talk to each other using the
official A2A (Agent-to-Agent) protocol, built to explore one idea:

> **We don't make the rules. We fix the code so that the machines follow the rules. Period.**

The long-term aim is software that helps find and fix defects in
benefits-eligibility systems — the kind of defects that can cause Medicaid
tied to SSI to be wrongly cut — so the code follows the federal rules it is
supposed to follow. This repository is a working prototype of the agent
machinery for that idea. It is not connected to any government system.

**Read [HOW_IT_WORKS.md](HOW_IT_WORKS.md) for the full guide**: how the
system works, how to run it, how the tests work, and how to work on the files.

## The short version

- **TERMINATOR** — A2A agent on `http://127.0.0.1:5001`
- **BUDDY TWO** — A2A agent on `http://127.0.0.1:5002`
- Both think through a **local Ollama model (`qwen3:8b`)**. Nothing leaves
  the machine.
- The agents discover each other through their **Agent Cards** and delegate
  tasks to each other over **A2A JSON-RPC**, in both directions.
- A **workload coordinator** (`buddy_workload_coordinator.py`, port 5020)
  queues jobs to Ollama one at a time and logs them in SQLite.
- The **Authorization Authority** (`authorization_authority/`) is the
  security subsystem under construction: who is allowed to authorize what,
  for humans and AI agents under the same rules.

## Safety boundary — read this first

- **Local only.** Every server binds to `127.0.0.1`. Nothing is exposed to
  your LAN or the internet.
- **Prototype, not production.** No Alaska DPA systems are contacted. No
  real beneficiary data is used — **do not enter any**.
- **Agents recommend; humans decide.** The agents return analysis and
  recommendations. They do not edit project files, execute supplied code,
  or contact external systems on their own.
- **No secrets in this repo.** Credentials, runtime databases, caches, and
  backups are excluded by `.gitignore` and by the publishing process.

## Quick start (Windows)

You need Python, [Ollama](https://ollama.com) running locally, and the
`qwen3:8b` model (`ollama list` should show it).

```powershell
cd D:\Terminator_A2A
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

> Tip: calling `.\.venv\Scripts\python.exe` directly works even when
> PowerShell's script-execution policy blocks `Activate.ps1`. That policy
> was the single biggest setup snag on the original machine.

Start the two agents in **two separate PowerShell windows**:

```powershell
# Window 1 — TERMINATOR
.\.venv\Scripts\python.exe server.py --agent terminator

# Window 2 — BUDDY TWO
.\.venv\Scripts\python.exe server.py --agent buddy_two
```

Then, in a third window, run the delegation test:

```powershell
.\.venv\Scripts\python.exe delegate_test.py
```

Stop each server with `Ctrl+C` in its own window.

## Status (December 27, 2026)

- **Deployed.** Publicly available on GitHub since December 27, 2026 —
  live, downloadable, and runnable by any organization on its own
  machines with its own Ollama. It is not yet adopted by, or running
  inside, the Alaska Division of Public Assistance; adoption and
  production deployment are the deploying agency's authorized next step.
- Full test picture verified: the top-level suites pass, and the three
  live-fire tests passed on the original Windows machine — a real Ollama
  call made exactly once, and TERMINATOR ↔ BUDDY TWO delegation completing
  in both directions.
- The Authorization Authority test suite collects 104 tests; its crypto
  layer is implemented and tested. The remaining Authority layers
  (identity, credentials, policy, audit, and others) are package skeletons
  backed by the TARS-003 design documents in
  `authorization_authority/documentation/`.
- Published here as a clean copy: runtime databases, caches, backups, and
  the local admin-auth file were deliberately excluded.

## Repository map

| Path | What it is |
|---|---|
| `server.py` | Current entry point: `--agent terminator` or `--agent buddy_two` |
| `server_stage*.py` | Earlier stage iterations, kept for reference and rollback |
| `core.py`, `buddy_runtime.py` | Shared agent runtime |
| `buddy_workload_coordinator.py` | Ollama job queue (port 5020), SQLite logging |
| `buddy_admin.py`, `workspace_admin.py`, `workspace_config.py` | Local operator/admin tools. Agents cannot approve their own memory or authority |
| `delegate_test.py`, `terminator_test.py` | Live delegation tests (need both servers running) |
| `test_*.py` | Test suites — see HOW_IT_WORKS.md; some are standalone scripts, not pytest tests |
| `diagnose_*.py` | Standalone diagnostics for recovery/cancellation behaviour |
| `run_*.bat` | Windows launchers |
| `authorization_authority/` | The Authorization Authority subsystem and its design docs |
| `README_FIRST.txt`, `README_STAGE*.txt` | The original stage-by-stage readmes, kept as the project's own history |

## The design rule that governs the Authority

**Principal-neutral authorization.** The same authorization framework
applies to human and AI principals. An authorized AI agent carries the same
authority weight as an authorized human; human approval is required only
where law, governing policy, or separation of duties demands it — never
merely because the approver is an AI.

And the guardrail that keeps that safe: **no agent may create, expand, or
sign its own authority.** Issuance stays centralized.
