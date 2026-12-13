@echo off
cd /d "%~dp0"
where py >nul 2>&1
if errorlevel 1 (
  set "PYTHON=python"
) else (
  set "PYTHON=py -3"
)
%PYTHON% -m venv .venv
if errorlevel 1 goto fail
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto fail
 echo Open http://127.0.0.1:8000 in Chrome or Edge.
.venv\Scripts\python.exe app.py
pause
exit /b
:fail
 echo Installation failed. Install Python 3.10 or newer and check your internet connection.
pause
