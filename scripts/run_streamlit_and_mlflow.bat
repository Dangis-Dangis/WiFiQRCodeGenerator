@echo off
setlocal
set "ROOT=%~dp0.."
cd /d "%ROOT%"

if exist "%ROOT%\.venv\Scripts\python.exe" (
  "%ROOT%\.venv\Scripts\python.exe" "%~dp0run_streamlit_and_mlflow.py" %*
) else (
  echo ERROR: Create a venv at .venv and install requirements.txt first.
  echo   python -m venv .venv
  echo   .venv\Scripts\pip install -r requirements.txt
  exit /b 1
)
