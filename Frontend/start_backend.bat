@echo off
echo Starting DeepThread Multi-Agent Research Backend...
set PYTHONPATH=%~dp0..\Backend\src
cd /d "%~dp0..\Backend"
"%~dp0..\Backend\.venv\Scripts\python.exe" run_server.py
