@echo off
rem Starts the website AND a public https link for phones/other computers (keep this window open).
rem The login (user + password) is in site_login.txt. The link is also written to public_link.txt.
cd /d "%~dp0"
".venv\Scripts\python.exe" shrimp_health_app.py --models models --lan --public
pause
