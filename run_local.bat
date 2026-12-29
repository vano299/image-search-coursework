@echo off
cd /d "%~dp0"

set "PY="
py -3.12 --version >nul 2>&1 && set "PY=py -3.12"
if not defined PY (py -3.11 --version >nul 2>&1 && set "PY=py -3.11")
if not defined PY python -c "import sys; sys.exit(0 if sys.version_info.minor in [11,12] else 1)" >nul 2>&1 && set "PY=python"
if not defined PY (
  echo Python 3.11 or 3.12 not found. Install Python 3.11 from python.org and tick Add python.exe to PATH.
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
set "HF_HUB_DOWNLOAD_TIMEOUT=120"
set "HF_HUB_DISABLE_SYMLINKS_WARNING=1"
set "PIP_DISABLE_PIP_VERSION_CHECK=1"
set "NO_PROXY=127.0.0.1,localhost"

echo Installing libraries - first run takes 5-15 minutes, do not close this window...
"%VPY%" -m pip install --default-timeout=120 --retries 10 -r requirements.txt
if errorlevel 1 (
  echo Library installation failed. Check the internet connection and run this file again. Already downloaded files are reused.
  pause
  exit /b 1
)

echo Starting the API in a new window...
start "API" /d "%~dp0" cmd /k ""%VPY%" -m uvicorn src.api:app --host 127.0.0.1 --port 8000"
echo Waiting for the API to load the model - the first run can take several minutes...
set /a TRIES=0

:wait
set /a TRIES+=1
"%VPY%" -c "import urllib.request as u; u.build_opener(u.ProxyHandler({})).open('http://127.0.0.1:8000/health', timeout=3)" >nul 2>&1
if not errorlevel 1 goto ready
if %TRIES% GEQ 180 goto failed
timeout /t 5 >nul
goto wait

:failed
echo The API did not start. Read the error in the API window.
pause
exit /b 1

:ready
echo API is ready. Starting the web interface. Open http://127.0.0.1:7860 in your browser.
"%VPY%" -m src.ui
pause
