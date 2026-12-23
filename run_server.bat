@echo off
REM Run the SIGMAX PC server (needs Python: https://python.org)
cd /d "%~dp0"
python server.py || py server.py
pause
