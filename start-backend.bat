
@echo off
setlocal

echo =====================================
echo        Starting HRFlow Project
echo =====================================

REM Check backend virtual environment
if not exist "%~dp0backend\.venv\Scripts\activate.bat" (
    echo Backend virtual environment not found.
    echo Creating virtual environment...

    cd /d "%~dp0backend"
    python -m venv .venv

    if errorlevel 1 (
        echo Failed to create virtual environment.
        pause
        exit /b 1
    )

    .venv\Scripts\python.exe -m pip install -r requirements.txt
)

REM Check frontend dependencies
if not exist "%~dp0frontend\hrflow-angular\node_modules" (
    echo Angular dependencies not found.
    echo Installing Angular dependencies...

    cd /d "%~dp0frontend\hrflow-angular"
    call npm install

    if errorlevel 1 (
        echo Failed to install Angular dependencies.
        pause
        exit /b 1
    )
)

REM Start Backend with activated virtual environment
start "HRFlow Backend" cmd.exe /k "cd /d "%~dp0backend" && call .venv\Scripts\activate.bat && python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload"

REM Start Angular Frontend
start "HRFlow Angular" cmd.exe /k "cd /d "%~dp0frontend\hrflow-angular" && npm start"

echo.
echo Backend and Angular startup commands launched.
echo.
pause
