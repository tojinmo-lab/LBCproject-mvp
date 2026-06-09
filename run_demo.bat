@echo off
REM LBC kiosk demo launcher (ASCII only to avoid encoding issues).
REM The app UI itself is still in Korean.
cd /d "%~dp0"

echo [1/4] Seeding ingredient and ad data...
backend\.venv\Scripts\python.exe data\seed_db.py

echo [2/4] Building frontend...
cd /d "%~dp0frontend"
call npm.cmd run build
cd /d "%~dp0"

echo [3/4] Starting backend at http://localhost:8000 ...
start "LBC Backend" cmd /k "cd backend && .venv\Scripts\python.exe -m uvicorn app.main:app --port 8000"

echo [4/4] Starting frontend at http://localhost:5173 ...
start "LBC Frontend" cmd /k "cd frontend && npm.cmd run preview -- --port 5173"

echo Waiting for servers to start...
timeout /t 7 >nul
start "" "http://localhost:5173"

echo.
echo Demo is running. Open http://localhost:5173 in your browser.
echo To stop: close the two windows titled "LBC Backend" and "LBC Frontend".
pause
