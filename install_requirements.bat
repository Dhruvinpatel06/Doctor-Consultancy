@echo off
setlocal EnableDelayedExpansion

:: ============================================================
:: install_requirements.bat
:: Doctor Consulting System -- Install Requirements
:: ============================================================

title DCS -- Install Requirements

set SCRIPT_DIR=%~dp0

echo.
echo ============================================================
echo   Doctor Consulting System -- Install Requirements
echo ============================================================
echo.

:: ── Check Python ─────────────────────────────────────────────
where python >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo   [ERROR] Python not found in PATH.
    echo          Download from https://python.org and re-run.
    pause
    exit /b 1
)
for /f "tokens=2 delims= " %%V in ('python --version 2^>^&1') do set PY_VER=%%V
echo   Python %PY_VER% found.
echo.

:: ── Upgrade pip first ────────────────────────────────────────
echo [1/3] Upgrading pip...
python -m pip install --upgrade pip --quiet
if %ERRORLEVEL% EQU 0 (
    echo       OK
) else (
    echo       [WARN] pip upgrade failed -- continuing anyway.
)

:: ── Install flask ────────────────────────────────────────────
echo.
echo [2/3] Installing flask...
python -m pip install flask --quiet
if %ERRORLEVEL% EQU 0 (
    for /f "delims=" %%V in ('python -c "import importlib.metadata; print(importlib.metadata.version('flask'))"') do set FLASK_VER=%%V
    echo       OK -- flask %FLASK_VER%
) else (
    echo       [ERROR] flask install failed.
    echo              Try manually: python -m pip install flask
    pause
    exit /b 1
)

:: ── Install oracledb ─────────────────────────────────────────
echo.
echo [3/3] Installing oracledb...
python -m pip install oracledb --quiet
if %ERRORLEVEL% EQU 0 (
    for /f "delims=" %%V in ('python -c "import oracledb; print(oracledb.__version__)"') do set ORA_VER=%%V
    echo       OK -- oracledb %ORA_VER%
) else (
    echo       [ERROR] oracledb install failed.
    echo              Try manually: python -m pip install oracledb
    pause
    exit /b 1
)

:: ── Final verification ───────────────────────────────────────
echo.
echo ============================================================
echo   Verifying installations...
echo ============================================================

python -c "import flask" >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    echo   [PASS] flask      is importable.
) else (
    echo   [FAIL] flask      import failed.
)

python -c "import oracledb" >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    echo   [PASS] oracledb   is importable.
) else (
    echo   [FAIL] oracledb   import failed.
)

echo.
echo ============================================================
echo   All requirements installed successfully.
echo   Next: run setup_db.bat
echo ============================================================
echo.
timeout /t 3 /nobreak >nul
endlocal
exit /b 0
