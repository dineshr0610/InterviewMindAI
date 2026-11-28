@echo off
title InterviewMind AI Backend
rem Prefer run.bat, which checks dependencies first. This starts only the backend.
cd /d "%~dp0backend"
if exist "..\.venv\Scripts\python.exe" (
    "..\.venv\Scripts\python.exe" -m uvicorn main:app --host 127.0.0.1 --port 8000
) else (
    python -m uvicorn main:app --host 127.0.0.1 --port 8000
)
pause
