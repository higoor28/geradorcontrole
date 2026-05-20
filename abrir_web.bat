@echo off
cd /d "%~dp0"
start "" http://127.0.0.1:8080
"C:\Users\higoo\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe" web_app.py
