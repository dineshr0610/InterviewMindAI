@echo off
rem InterviewMind AI: check (see scripts\launcher.ps1)
setlocal
cd /d "%~dp0"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\launcher.ps1" -Action check
set "RC=%ERRORLEVEL%"
if not "%RC%"=="0" echo. & echo check.bat finished with errors (exit code %RC%).
if /i not "%~1"=="--no-pause" pause
exit /b %RC%
