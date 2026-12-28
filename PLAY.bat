@echo off
REM TERMINATOR / Operation Digital Buddy -- double-click launcher.
REM Calls the venv Python directly, so PowerShell's script-execution
REM policy never gets a say.
cd /d %~dp0
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" play.py
) else (
    python play.py
)
pause
