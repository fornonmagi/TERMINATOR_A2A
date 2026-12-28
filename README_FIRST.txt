OPERATION DIGITAL BUDDY — LOCAL A2A DEMO
=========================================

This is a local-only prototype for your existing Windows/Ollama setup.
It creates two separate A2A agents using the official a2a-sdk package:
  TERMINATOR  http://127.0.0.1:5001
  BUDDY TWO   http://127.0.0.1:5002

Both use your existing Ollama model qwen3:8b.
The A2A servers bind ONLY to 127.0.0.1. They are not exposed to your LAN
or the internet. No DPA systems are contacted.

IMPORTANT:
- This is a prototype, not a production-secure deployment.
- Do not send real beneficiary information or other sensitive data.
- Stop each server with Ctrl+C in its own PowerShell window.
- The first model response may take a little while.

INSTALL:
1. Extract this folder into D:\Terminator_A2A (merge/overwrite only if asked;
   back up anything already in that folder first).
2. Open PowerShell and run:
      D:
      cd D:\Terminator_A2A
      .\.venv\Scripts\Activate.ps1
3. Install Uvicorn if it is not already installed:
      python -m pip install uvicorn
4. Confirm Ollama is running and the model exists:
      ollama list
   Confirm qwen3:8b appears in the list.

RUN:
Open TWO separate PowerShell windows.

WINDOW 1 — TERMINATOR:
      D:
      cd D:\Terminator_A2A
      .\.venv\Scripts\Activate.ps1
      python server.py --agent terminator

WINDOW 2 — BUDDY TWO:
      D:
      cd D:\Terminator_A2A
      .\.venv\Scripts\Activate.ps1
      python server.py --agent buddy_two

TEST:
Open a THIRD PowerShell window:
      D:
      cd D:\Terminator_A2A
      .\.venv\Scripts\Activate.ps1
      python delegate_test.py

The test script discovers Buddy Two's Agent Card, then sends it a real A2A
JSON-RPC task and prints the returned task/artifact text.

If the SDK reports an import/API error, copy the complete error text.
Do not change package versions or paste credentials into chat.
