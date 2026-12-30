@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Creating Python virtual environment...
  py -3 -m venv .venv
)
call .venv\Scripts\activate
python -m pip install -r requirements.txt
echo.
echo Starting EnterpriseTrack...
start "" http://127.0.0.1:8001
python -m uvicorn backend.main:app --reload --port 8001
pause
