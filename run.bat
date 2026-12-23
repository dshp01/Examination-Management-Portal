@echo off
title Examination Management Portal (EMP)
echo ========================================================
echo   Examination Management Portal (EMP)
echo   Flask + SQLite + Bootstrap 5
echo ========================================================
echo.

REM Try to find Python in common locations
set PYTHON_EXE=

where python >nul 2>&1
if %errorlevel% equ 0 (
    python --version >nul 2>&1
    if %errorlevel% equ 0 (
        set PYTHON_EXE=python
    )
)

if "%PYTHON_EXE%"=="" (
    if exist "C:\Users\harsh\AppData\Local\Temp\py311\python.exe" (
        set PYTHON_EXE=C:\Users\harsh\AppData\Local\Temp\py311\python.exe
    )
)

if "%PYTHON_EXE%"=="" (
    echo [ERROR] Python not found. Please install Python 3.10+ from:
    echo         https://www.python.org/downloads/
    echo         IMPORTANT: Check "Add python.exe to PATH" during install!
    echo.
    pause
    exit /b 1
)

echo Python found. Checking packages...

%PYTHON_EXE% -c "import flask" >nul 2>&1
if %errorlevel% neq 0 (
    echo Installing required packages...
    %PYTHON_EXE% -m pip install Flask Flask-SQLAlchemy Flask-Login Werkzeug --quiet
)

echo.
echo ========================================================
echo   Starting portal at http://127.0.0.1:5000
echo.
echo   Login Accounts:
echo     Admin:    admin@portal.com       / admin123
echo     Examiner: rajesh@portal.com      / examiner123
echo     Student:  harsh@student.portal.com / student123
echo.
echo   Press Ctrl+C to stop the server.
echo ========================================================
echo.

start "" cmd /c "timeout /t 2 /nobreak >nul & start http://127.0.0.1:5000"

%PYTHON_EXE% app.py

pause
