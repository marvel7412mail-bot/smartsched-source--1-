@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\activate.bat (
  echo Virtual environment not found.
  echo Run: python -m venv .venv
  exit /b 1
)
call .venv\Scripts\activate.bat
python manage.py runserver
