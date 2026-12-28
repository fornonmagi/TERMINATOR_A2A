# How It Works — and How to Work on the Files

A plain-language guide to the TERMINATOR_A2A prototype: what each part does,
how a task flows through the system, how to run everything, how the tests
are organized, and the rules to follow when changing the code.

For the quick start, see [README.md](README.md).

---

## 1. The idea in one page

Benefits-eligibility software decides whether people keep help they are
legally entitled to — including Medicaid that follows automatically from
SSI. When that software misapplies a federal rule, people can lose coverage
they should never have lost.

This project is the agent machinery for fighting that class of bug:

- Agents that can **review** code, documents, and rules, and **explain**
  what they find with evidence.
- Agents that can **delegate** work to each other and check each other's
  analysis, instead of one model answering alone.
- An **Authorization Authority** that decides, rigorously, who or what is
  allowed to authorize an action — because an agent that helps fix rule
  systems has to follow rules itself.

The governing principle, over everything:

> **We don't make the rules. We fix the code so that the machines follow
> the rules. Period.**

This is "the good Terminator": authority that is borrowed, scoped, and
logged — never self-created.

## 2. Architecture

Everything runs on one machine. Nothing binds to anything but localhost.

```
                 ┌─────────────────────────────────────────────┐
                 │                 One PC                       │
                 │                                             │
  A2A JSON-RPC   │   ┌────────────┐        ┌────────────┐      │
 ───────────────►│   │ TERMINATOR │◄──────►│  BUDDY TWO │      │
                 │   │ port 5001  │ deleg. │  port 5002 │      │
                 │   └─────┬──────┘        └─────┬──────┘      │
                 │         │                     │             │
                 │         ▼                     ▼             │
                 │   ┌───────────────────────────────────┐     │
                 │   │  Workload coordinator (port 5020) │     │
                 │   │  one Ollama job at a time, SQLite │     │
                 │   └─────────────────┬─────────────────┘     │
                 │                     ▼                       │
                 │   ┌───────────────────────────────────┐     │
                 │   │  Ollama  ·  model qwen3:8b        │     │
                 │   │  http://127.0.0.1:11434           │     │
                 │   └───────────────────────────────────┘     │
                 │                                             │
                 │   Authorization Authority (subsystem,       │
                 │   under construction — see §7)              │
                 └─────────────────────────────────────────────┘
```

### The two agents

- **TERMINATOR** (`server.py --agent terminator`, port 5001) and
  **BUDDY TWO** (`server.py --agent buddy_two`, port 5002) are separate
  A2A servers built on the official `a2a-sdk`.
- Each publishes an **Agent Card** describing itself. That is how they
  find each other — no hard-coded introductions.
- Each agent's "thinking" is a call to the local Ollama model. There is no
  cloud model anywhere in the loop.

### How a task flows

1. A client (a person, a test script, or the other agent) sends a task to
   an agent over A2A JSON-RPC.
2. The receiving agent may do the work itself, or **delegate**: it
   discovers the other agent's Agent Card and sends a sub-task.
3. Model calls go through the **workload coordinator**, which feeds jobs
   to Ollama one at a time and logs them in SQLite, so two agents never
   stampede the local model at once.
4. Results come back as A2A artifacts, and the task ends in a completed
   state. Delegation has been verified in **both directions**:
   TERMINATOR → BUDDY TWO and BUDDY TWO → TERMINATOR.

### The shared workspace (Stage 3 and later)

Later server stages add a shared SQLite workspace:

- Both agents can read **approved project notes**.
- TERMINATOR can hand BUDDY TWO the original assignment plus its
  first-pass analysis for a **peer review**; the final response records
  both passes.
- Task history — assignment, analysis, review, delegation status — is
  recorded in the shared database.
- **Only a human operator can add or approve notes**, using
  `workspace_admin.py`. Agents cannot write their own memory.

### Evidence discipline

Agent prompts require answers to distinguish:

- facts supplied or verified from the material at hand,
- assumptions,
- recommendations,
- and unknowns.

"Verified from supplied material" is not the same as "verified against an
authoritative source," and the system is expected to say which one it
means. A model can still make mistakes; the labels are discipline, not a
guarantee.

## 3. Setup

Prerequisites:

- Windows with Python 3 (the project was developed on the author's PC).
- [Ollama](https://ollama.com) installed and running, with the model
  pulled: `ollama list` should show `qwen3:8b`.
- The project folder, e.g. `D:\Terminator_A2A`, with its virtual
  environment (`.venv`).

Install the Python dependencies:

```powershell
cd D:\Terminator_A2A
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

**PowerShell execution policy.** The classic instructions activate the
venv with `.\.venv\Scripts\Activate.ps1`. On a default Windows machine
that step fails — PowerShell refuses to run scripts. You do not need to
change the policy: call the venv's Python directly
(`.\.venv\Scripts\python.exe ...`) everywhere. Every command in this
guide is written that way.

## 4. Running it

Open **two** PowerShell windows.

```powershell
# Window 1 — TERMINATOR
cd D:\Terminator_A2A
.\.venv\Scripts\python.exe server.py --agent terminator

# Window 2 — BUDDY TWO
cd D:\Terminator_A2A
.\.venv\Scripts\python.exe server.py --agent buddy_two
```

The first model response may take a while; that is normal for a local
model. Stop each server with `Ctrl+C` in its own window.

Stage servers (`server_stage2.py` … `server_stage4.py`) can be run the
same way with the same `--agent` arguments. They are earlier iterations
kept for reference and rollback — `server.py` is the current entry point.

## 5. Testing

There are three kinds of tests in this repo. Knowing which is which saves
real confusion — pytest will happily "collect" files that were never
meant for it, and report failures that are not failures.

### a) Pytest suites

The genuine pytest suites, run from the project root:

```powershell
.\.venv\Scripts\python.exe -m pytest test_stage3_4.py test_stage3_5.py test_stage4.py test_buddy_workload_supervisor.py
```

The Authorization Authority has its own suite:

```powershell
cd authorization_authority
python -m pytest tests
```

It collects **104 tests**. Note: the Windows CNG crypto tests require
Windows APIs (`ctypes.WinDLL`) and cannot pass on Linux — that is an
environment limit, not a code defect.

### b) Live-fire tests (need the real system up)

These need Ollama running and, for the delegation tests, both servers up:

- `test_buddy_runtime_a2a.py` — starts a test agent, discovers its Agent
  Card, sends a real document-review task, and confirms the real Ollama
  model was called **exactly once**.
- `delegate_test.py` — TERMINATOR discovers BUDDY TWO and delegates.
- `terminator_test.py` — the reverse direction.

All three passed on the original machine on December 27, 2026, with tasks
reaching `TASK_STATE_COMPLETED` in both directions.

### c) Standalone scripts

Files like `test_buddy_runtime_*.py` and `test_buddy_workload_*.py`
(other than the suites above) are **standalone scripts**: run them
directly with Python and read their PASS/FAIL output. Do not judge them
by whether pytest can collect them.

The `diagnose_*.py` files are standalone diagnostics for specific
recovery and cancellation behaviours.

## 6. How to work on the files

### Ground rules

1. **Local only, always.** Servers bind to `127.0.0.1`. Any change that
   exposes a port beyond localhost is out of bounds for this prototype.
2. **No real data.** Never enter real beneficiary information,
   credentials, or confidential data — in prompts, tests, fixtures, or
   notes.
3. **Agents recommend; humans decide.** The human-approval boundary is a
   feature: agents do not edit files, execute supplied code, or contact
   external systems on their own authority.
4. **No secrets in the repo.** The local admin-auth file
   (`buddy_admin_auth.json`), runtime databases, caches, and backups are
   excluded on purpose. If a file holds a secret or a hash of one, it
   does not get committed — no exceptions.
5. **Keep the stage history.** Earlier `server_stage*.py` files and the
   `README_STAGE*.txt` readmes are the project's own record of how it
   grew. Add new stages alongside; don't delete the trail.

### Making a change

1. Work in a copy or a branch; keep the running folder stable.
2. Make the smallest change that does the job.
3. Compile-check what you touched:
   `.\.venv\Scripts\python.exe -m py_compile <file.py>`
4. Run the relevant tests from §5 — the pytest suite for your area, and
   the live-fire tests if you touched delegation or the runtime.
5. If you changed behaviour, update the matching readme or this guide in
   the same change. Documentation that describes a system that no longer
   exists is worse than none.

### A note on helpers named `test`

A helper function literally named `test` will be collected by pytest as
a test and fail. Name helpers `run_case`, `check_…`, anything else. (This
one is written down because it already bit this project once.)

## 7. The Authorization Authority

`authorization_authority/` is the security subsystem: the part that will
decide who or what may authorize an action, and prove it afterwards.

**Design rule — principal-neutral authorization.** The same framework
applies to human and AI principals. Human approval is required only where
law, governing policy, or separation of duties demands it — never merely
because the approver is an AI. An AI agent authorized by the Department
carries the same authority weight as an authorized human.

**Guardrails.**

- No agent may create, expand, or sign its own authority.
- Credential issuance stays centralized.
- Agents get no direct access to the Authority database or private
  signing keys.
- Integration with anything real is gated on: implementation completion,
  full security acceptance, independent security review, integration
  design review, and explicit project-owner authorization.

**What exists today.**

- The **crypto layer** is implemented and tested: provider interface and
  registry, models, profiles, and a Windows CNG provider (with capability
  discovery and signing probes).
- The other layers — identity, credentials, authorization, audit,
  communication, monitoring, storage, administration, organizations —
  are package skeletons, with their intended design written out in the
  TARS-003 documents under `authorization_authority/documentation/`
  (implementation plans v0.2/v0.3, TERM-ADR-001, TERM-ARCH-ACQ-001).
- Those design documents are the specification for building the layers
  out. Read them before writing Authority code.

## 8. What this is not

- Not a production system, and not connected to Alaska DPA, any state
  system, or any external service.
- Not a rules engine: the agents reason with a language model; they do
  not themselves encode federal eligibility rules.
- Not a promise of access: working against real eligibility systems
  would require state-granted accounts, agreements, and authorization —
  by design, and by law.

## 9. History, briefly

Built by Gregory Young in November–December 2026, originally through a
copy-paste relay with an AI assistant into PowerShell on his own PC, in
stages (Stage 2 → Stage 4 servers, the shared workspace, the workload
coordinator, and the Authority design). Repaired, live-fire tested, and
published to GitHub on December 27, 2026.
