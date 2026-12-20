@echo off
rem Opens the labelling tool for the photos in "Images for testing"
cd /d "%~dp0"
".venv\Scripts\python.exe" scripts\label_tool.py "Images for testing"
if errorlevel 1 pause
