@echo off
cd /d D:\Terminator-A2A
call .venv\Scripts\activate.bat
python server.py --agent terminator
pause
