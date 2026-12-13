@echo off
cd /d "%~dp0backend"
if not exist ".venv\Scripts\python.exe" (
  echo Creating backend virtual environment...
  python -m venv .venv
)
call ".venv\Scripts\activate.bat"
echo Installing/checking backend dependencies...
python -m pip install -r requirements.txt
if errorlevel 1 (
  echo Backend dependency installation failed. Check your internet connection and Python installation.
  pause
  exit /b 1
)
echo Starting Recruitment Intelligence API...
python -m uvicorn main:app --reload --port 8000
pause
