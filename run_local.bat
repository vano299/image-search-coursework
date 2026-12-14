@echo off
cd /d "%~dp0"

set "PY="
py -3.12 --version >nul 2>&1 && set "PY=py -3.12"
if not defined PY (py -3.11 --version >nul 2>&1 && set "PY=py -3.11")
if not defined PY (python --version >nul 2>&1 && set "PY=python")
if not defined PY (
  echo Python not found. Install Python 3.11 from python.org and tick Add python.exe to PATH.
  pause
  exit /b 1
)

if not exist "data\index.faiss" (
  echo ERROR: data\index.faiss not found. Put index.faiss and meta.db into the data folder.
  pause
  exit /b 1
)
if not exist "data\meta.db" (
  echo ERROR: data\meta.db not found. Put index.faiss and meta.db into the data folder.
  pause
  exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
  echo Creating virtual environment...
  %PY% -m venv .venv
)
set "VPY=%~dp0.venv\Scripts\python.exe"

echo Installing libraries - first run takes 5-15 minutes...
"%VPY%" -m pip install -q -r requirements.txt
if errorlevel 1 (
  echo Library installation failed. Use Python 3.11 or 3.12 and send the error text.
  pause
  exit /b 1
)

echo Starting the API in a new window...
start "API" /d "%~dp0" cmd /k ""%VPY%" -m uvicorn src.api:app --host 127.0.0.1 --port 8000"
echo Waiting 40 seconds for the API to load the model...
timeout /t 40 >nul
echo Starting the web interface: open http://127.0.0.1:7860 in your browser
"%VPY%" -m src.ui
pause
