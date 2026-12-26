@echo off
cd /d "%~dp0"
setlocal
set "NB_DB_MODE=sqlite"
if not exist ".venv\Scripts\python.exe" (
  where py >nul 2>nul
  if errorlevel 1 (
    python -m venv .venv
  ) else (
    py -3 -m venv .venv
  )
  if errorlevel 1 goto fail
)
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto fail
".venv\Scripts\python.exe" seed.py
if errorlevel 1 goto fail
echo.
echo Open http://127.0.0.1:5003 in your browser after Flask starts.
echo Keep this window open. Press Ctrl+C to stop the server.
".venv\Scripts\python.exe" app.py
pause
exit /b
:fail
echo.
echo Setup did not finish. Check the message above and send a screenshot.
pause
exit /b 1
