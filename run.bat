@echo off
setlocal EnableDelayedExpansion

:: ============================================================
:: run.bat
:: Doctor Consulting System -- Start Application
:: Oracle 23ai Free Edition
:: ============================================================

title DCS -- Doctor Consulting System

cd /d "%~dp0"
set HELPERS=_db_helpers


if exist "%HELPERS%\db_env.bat" (
    call "%HELPERS%\db_env.bat"
) else (
    set DB_USER=system
    set DB_PASS=1111
    set DB_DSN=localhost:1521/FREE
)

set FLASK_PORT=5000
set FLASK_HOST=127.0.0.1

echo.
echo ============================================================
echo   Doctor Consulting System -- Starting Application
echo   Oracle 23ai Free Edition
echo ============================================================
echo.

:: ── Pre-flight 1: Python ─────────────────────────────────────
echo [CHECK 1/5] Python...
where python >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo   [ERROR] Python not found in PATH.
    echo          Install Python 3.8+ from https://python.org
    pause
    exit /b 1
)
for /f "tokens=2 delims= " %%V in ('python --version 2^>^&1') do set PY_VER=%%V
echo          OK -- Python %PY_VER%

:: ── Pre-flight 2: Required packages ─────────────────────────
echo [CHECK 2/5] Required packages (flask, oracledb)...
python -c "import flask, oracledb" >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo   [WARN] Missing packages. Installing now...
    python -m pip install flask oracledb --quiet
    if %ERRORLEVEL% NEQ 0 (
        echo   [ERROR] Install failed. Run: install_requirements.bat
        pause
        exit /b 1
    )
    echo          Packages installed successfully.
) else (
    echo          OK -- flask and oracledb are installed.
)

:: ── Pre-flight 3: Oracle service ─────────────────────────────
echo [CHECK 3/5] Oracle database service...
sc query OracleServiceFREE >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    sc query OracleServiceFREE | findstr "RUNNING" >nul 2>&1
    if %ERRORLEVEL% NEQ 0 (
        echo   [WARN] OracleServiceFREE is not running. Attempting to start...
        net start OracleServiceFREE >nul 2>&1
        if %ERRORLEVEL% NEQ 0 (
            echo   [ERROR] Could not start OracleServiceFREE.
            echo          Open services.msc and start it manually.
            pause
            exit /b 1
        )
        echo          OracleServiceFREE started.
        timeout /t 3 /nobreak >nul
    ) else (
        echo          OK -- OracleServiceFREE is running.
    )
) else (
    echo   [WARN] OracleServiceFREE not found -- assuming Oracle is running.
)

:: ── Pre-flight 4: DB connectivity ───────────────────────────
echo [CHECK 4/5] Database connectivity...
python "%HELPERS%\check_db_ready.py" %DB_USER% %DB_PASS% %DB_DSN%
if %ERRORLEVEL% NEQ 0 (
    echo.
    echo   Cannot start without a working database connection.
    echo   Run setup_db.bat first.
    pause
    exit /b 1
)

:: ── Pre-flight 5: run.py exists ──────────────────────────────
echo [CHECK 5/5] Application entry point...
if not exist "run.py" (
    echo   [ERROR] run.py not found.
    pause
    exit /b 1
)
echo          OK -- run.py found.

:: ── Set environment variables ────────────────────────────────
echo.
echo [ENV] Setting environment variables...
set DCS_DB_USER=%DB_USER%
set DCS_DB_PASS=%DB_PASS%
set DCS_DB_DSN=%DB_DSN%
set DCS_DEBUG=true
echo       DCS_DB_USER = %DCS_DB_USER%
echo       DCS_DB_DSN  = %DCS_DB_DSN%
echo       DCS_DEBUG   = %DCS_DEBUG%

:: ── Check port 5000 is free ──────────────────────────────────
echo.
echo [PORT] Checking port %FLASK_PORT%...
netstat -an | findstr ":%FLASK_PORT% " | findstr "LISTENING" >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    echo   [WARN] Port %FLASK_PORT% is already in use.
    echo          If the app fails to start, close the other process first.
) else (
    echo          OK -- Port %FLASK_PORT% is free.
)

:: ── Launch Flask ─────────────────────────────────────────────
echo.
echo ============================================================
echo   Starting Flask server...
echo   URL   : http://%FLASK_HOST%:%FLASK_PORT%
echo   Health: http://%FLASK_HOST%:%FLASK_PORT%/api/health
echo   Stop  : Press CTRL+C in this window
echo ============================================================
echo.

:: Open browser after 2 second delay — hit /logout first to clear any stale session
start "" cmd /c "timeout /t 2 /nobreak >nul && start http://%FLASK_HOST%:%FLASK_PORT%/logout"

:: Start Flask (blocking)
cd /d "%~dp0"
python run.py

:: ── If Flask exits ───────────────────────────────────────────
echo.
echo ============================================================
echo   Server stopped.
echo ============================================================
echo.
pause
endlocal
