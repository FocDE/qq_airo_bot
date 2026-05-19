@echo off
cd /d "%~dp0"

if not exist config.json (
  copy config.example.json config.json >nul
  echo Created config.json from config.example.json. Please edit it before production use.
)

if not exist .venv (
  python -m venv .venv
)

call .venv\Scripts\activate.bat
python -m pip install -r requirements.txt
python -B bot.py
