@echo off
rem Opens the Shrimp Health Check website at http://127.0.0.1:7861 (keep this window open while using it)
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" shrimp_health_app.py --models models --lan
) else (
    python shrimp_health_app.py --models models --lan
)
pause
