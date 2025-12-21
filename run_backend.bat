@echo off
cd /d "%~dp0"
echo Starting EduQuill Backend...
.\venv\Scripts\uvicorn backend.main:app --reload --port 8000
pause
