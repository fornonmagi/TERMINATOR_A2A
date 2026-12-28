OPERATION DIGITAL BUDDY — STAGE 3.4
===================================
EVIDENCE-CONTROLLED SYNTHESIS ENGINE

PURPOSE
-------
Stage 3.3 detected invalid source quotations and relationship IDs, but its final
LLM synthesis could still repeat rejected relationships or make unsupported claims.
Stage 3.4 removes the LLM from the final synthesis step. Python now builds the
user-facing report from the structurally accepted comparison audit only.

WHAT CHANGED
------------
1. The independent review architecture is retained: BUDDY TWO receives the
   original assignment, not TERMINATOR's first-pass analysis.
2. The original BUDDY TWO review remains stored unchanged in review_records.
3. Comparison remains model-assisted, but Python validates finding IDs and
   quote traceability before accepting findings.
4. Quote matching accepts either exact verbatim matches or matches that differ
   only by Markdown emphasis/code markers and whitespace. The audit labels which
   kind of match occurred. Words and punctuation are not normalized away.
5. Each proposed relationship must reference accepted finding IDs, and its two
   quotations must trace to the specific findings it references. Invalid IDs,
   malformed values, duplicate pairs, and untraceable quotes are rejected.
6. Python derives unmatched candidates from accepted findings and accepted
   relationships. Unmatched means only that no accepted pair was recorded.
7. The final user-facing report is generated deterministically by Python from
   the audit. There is no second LLM synthesis call.
8. Model-generated summaries are intentionally omitted from the final report
   because source-quote provenance does not prove summary accuracy.
9. Relationship labels and rationales remain model proposals and are clearly
   marked for human review. This is not deterministic semantic comparison.
10. Existing database schema, task history, approved notes, and immutable
    review-record triggers are retained. No destructive migration is performed.
11. Both Agent Cards report version 0.3.4. Both agents bind to 127.0.0.1 only.

IMPORTANT LIMITATIONS / SAFETY
------------------------------
- This is still a local demonstration, not connected to Alaska DPA systems or
  agents. Do not imply otherwise.
- Do not enter real beneficiary information, credentials, or confidential data.
- The privacy screen is best-effort and is not a complete PII detector.
- Both agents use the same local Ollama model. This is separate-prompt review,
  not model diversity.
- The model may omit findings or misinterpret source text. Python validates
  structure and textual traceability, not completeness or semantic correctness.
- Model-proposed relationships and rationales require human review.
- Unmatched findings are not automatically unique, correct, or disagreements.
- No agent edits project files, executes submitted code, or contacts external systems.

INSTALL
-------
1. In BOTH Stage 3.3 server windows, press Ctrl+C to stop the servers.
2. Back up these existing files in D:\Terminator_A2A if desired:
      server_stage3_3.py
      workspace_admin.py
   Stage 3.4 uses a NEW server filename and does not require replacing Stage 3.3.
3. Extract this ZIP into D:\Terminator_A2A. Allow workspace_admin.py to be
   replaced by the included compatible Stage 3.4 display version, or keep your
   existing Stage 3.3 workspace_admin.py; both can read the same database.
4. In PowerShell:

   Set-Location D:\Terminator_A2A
   .\.venv\Scripts\python.exe -m py_compile .\server_stage3_4.py .\workspace_admin.py .\test_stage3_4.py
   .\.venv\Scripts\python.exe .\test_stage3_4.py

   The self-test uses only Python's standard library and does not contact Ollama.

5. Start BUDDY TWO in its own PowerShell window:

   Set-Location D:\Terminator_A2A
   .\.venv\Scripts\python.exe .\server_stage3_4.py --agent buddy_two

6. Start TERMINATOR in a second PowerShell window:

   Set-Location D:\Terminator_A2A
   .\.venv\Scripts\python.exe .\server_stage3_4.py --agent terminator

7. Verify both Agent Cards. Both should report version 0.3.4:

   Invoke-RestMethod http://127.0.0.1:5001/.well-known/agent-card.json
   Invoke-RestMethod http://127.0.0.1:5002/.well-known/agent-card.json

8. Run the existing delegate_test.py client:

   .\.venv\Scripts\python.exe .\delegate_test.py "Review the approved Operation Digital Buddy project boundary note. Identify exactly what it establishes, what it does not establish, and any security or engineering risks. Independently challenge assumptions. Separate provided facts, assumptions, recommendations, and unknowns. Do not invent policies, laws, dates, tests, or citations. Use hypothetical data only."

INSPECT THE NEW TASK
--------------------
   .\.venv\Scripts\python.exe .\workspace_admin.py history
   .\.venv\Scripts\python.exe .\workspace_admin.py show-task --id TASK_NUMBER

Expected final section: PYTHON-GENERATED EVIDENCE REPORT.
The report should include only structurally accepted source excerpts and
model-proposed relationships explicitly marked for human review. Rejected
items must remain in the audit and must not be reintroduced as accepted pairs.

ROLLBACK
--------
Stop Stage 3.4 servers with Ctrl+C, then start the preserved Stage 3.3 server:

   .\.venv\Scripts\python.exe .\server_stage3_3.py --agent buddy_two
   .\.venv\Scripts\python.exe .\server_stage3_3.py --agent terminator

Do not delete the shared database. Stage 3.4 makes no destructive database
migration and retains the existing Stage 3.3 task history and approved notes.
