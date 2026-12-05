@echo off
cd /d "%~dp0"
python -m transdic
if errorlevel 1 pause
