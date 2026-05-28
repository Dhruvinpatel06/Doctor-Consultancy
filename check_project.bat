@echo off
setlocal EnableDelayedExpansion

:: ============================================================
:: check_project.bat
:: Doctor Consulting System -- Full Project Health Check
:: Oracle 23ai Free Edition
:: ============================================================

title DCS -- Project Health Check

cd /d "%~dp0"
set HELPERS=_db_helpers


if exist "%HELPERS%\db_env.bat" (
    call "%HELPERS%\db_env.bat"
) else (
    set DB_USER=system
    set DB_PASS=1111
    set DB_DSN=localhost:1521/FREE
)

set PASS_COUNT=0
set FAIL_COUNT=0
set WARN_COUNT=0

echo.
echo ============================================================
echo   Doctor Consulting System -- Project Health Check
echo   Oracle 23ai Free Edition
echo ============================================================
echo.

:: ============================================================
:: SECTION 1 -- Python Environment
:: ============================================================
echo [SECTION 1] Python Environment
echo ------------------------------------------------------------

where python >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo   [FAIL] Python not found in PATH.
    echo          Install Python 3.8+ from https://python.org
    set /a FAIL_COUNT+=1
    goto :section2
)

for /f "tokens=2 delims= " %%V in ('python --version 2^>^&1') do set PY_VER=%%V
echo   [PASS] Python found: %PY_VER%
set /a PASS_COUNT+=1

for /f "tokens=1,2 delims=." %%A in ("%PY_VER%") do (
    set PY_MAJOR=%%A
    set PY_MINOR=%%B
)
if %PY_MAJOR% LSS 3 (
    echo   [FAIL] Python 3.8+ required. Found: %PY_VER%
    set /a FAIL_COUNT+=1
) else (
    if %PY_MINOR% LSS 8 (
        echo   [FAIL] Python 3.8+ required. Found: %PY_VER%
        set /a FAIL_COUNT+=1
    ) else (
        echo   [PASS] Python version is compatible.
        set /a PASS_COUNT+=1
    )
)

where pip >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    echo   [PASS] pip found.
    set /a PASS_COUNT+=1
) else (
    echo   [WARN] pip not found in PATH.
    set /a WARN_COUNT+=1
)

:: ============================================================
:: SECTION 2 -- Required Python Packages
:: ============================================================
:section2
echo.
echo [SECTION 2] Required Python Packages
echo ------------------------------------------------------------

python -c "import flask" >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo   [WARN] flask not installed. Installing now...
    python -m pip install flask >nul 2>&1
    if %ERRORLEVEL% EQU 0 (
        echo   [PASS] flask installed successfully.
        set /a PASS_COUNT+=1
    ) else (
        echo   [FAIL] flask install failed. Run: python -m pip install flask
        set /a FAIL_COUNT+=1
    )
) else (
    for /f "delims=" %%V in ('python -c "import flask; print(flask.__version__)"') do set FLASK_VER=%%V
    echo   [PASS] flask      version: %FLASK_VER%
    set /a PASS_COUNT+=1
)

python -c "import oracledb" >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo   [WARN] oracledb not installed. Installing now...
    python -m pip install oracledb >nul 2>&1
    if %ERRORLEVEL% EQU 0 (
        echo   [PASS] oracledb installed successfully.
        set /a PASS_COUNT+=1
    ) else (
        echo   [FAIL] oracledb install failed. Run: python -m pip install oracledb
        set /a FAIL_COUNT+=1
    )
) else (
    for /f "delims=" %%V in ('python -c "import oracledb; print(oracledb.__version__)"') do set ORA_VER=%%V
    echo   [PASS] oracledb   version: %ORA_VER%
    set /a PASS_COUNT+=1
)

:: ============================================================
:: SECTION 3 -- Oracle Database Service
:: ============================================================
echo.
echo [SECTION 3] Oracle Database Service (23ai Free)
echo ------------------------------------------------------------

sc query OracleServiceFREE >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    sc query OracleServiceFREE | findstr "RUNNING" >nul 2>&1
    if %ERRORLEVEL% EQU 0 (
        echo   [PASS] OracleServiceFREE is RUNNING.
        set /a PASS_COUNT+=1
    ) else (
        echo   [FAIL] OracleServiceFREE is STOPPED. Run: net start OracleServiceFREE
        set /a FAIL_COUNT+=1
    )
) else (
    echo   [WARN] OracleServiceFREE not found.
    set /a WARN_COUNT+=1
)

sc query OracleOraDB23Home1TNSListener >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    sc query OracleOraDB23Home1TNSListener | findstr "RUNNING" >nul 2>&1
    if %ERRORLEVEL% EQU 0 (
        echo   [PASS] OracleOraDB23Home1TNSListener is RUNNING.
        set /a PASS_COUNT+=1
    ) else (
        echo   [FAIL] OracleOraDB23Home1TNSListener is STOPPED.
        set /a FAIL_COUNT+=1
    )
) else (
    echo   [WARN] OracleOraDB23Home1TNSListener not found.
    set /a WARN_COUNT+=1
)

netstat -an | findstr ":1521" | findstr "LISTENING" >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    echo   [PASS] Port 1521 is LISTENING.
    set /a PASS_COUNT+=1
) else (
    echo   [FAIL] Port 1521 is NOT listening.
    set /a FAIL_COUNT+=1
)

:: ============================================================
:: SECTION 4 -- Database Connectivity
:: ============================================================
echo.
echo [SECTION 4] Database Connectivity
echo ------------------------------------------------------------

python "%HELPERS%\check_conn.py" %DB_USER% %DB_PASS% %DB_DSN%
if %ERRORLEVEL% EQU 0 (
    set /a PASS_COUNT+=1
) else (
    set /a FAIL_COUNT+=1
)

:: ============================================================
:: SECTION 5 -- Required Project Files
:: ============================================================
echo.
echo [SECTION 5] Required Project Files
echo ------------------------------------------------------------

for %%F in (
    "config.py"
    "run.py"
    "requirements.txt"
    "hospital_schema.sql"
    "insert_sample_data.sql"
    "verify_schema.sql"
    "db_test.py"
    "database\__init__.py"
    "database\connection.py"
    "core_logic\__init__.py"
    "models\__init__.py"
    "app\__init__.py"
    "app\routes_patient.py"
    "app\routes_receptionist.py"
    "app\routes_doctor.py"
    "app\routes_pharmacist.py"
) do (
    if exist "%%~F" (
        echo   [PASS] %%~F
        set /a PASS_COUNT+=1
    ) else (
        echo   [FAIL] %%~F  ^<-- MISSING
        set /a FAIL_COUNT+=1
    )
)

for %%D in ("templates" "static" "static\css" "static\js") do (
    if exist "%%~D\" (
        echo   [PASS] %%~D\
        set /a PASS_COUNT+=1
    ) else (
        echo   [WARN] %%~D\ missing -- needed in Phase 5
        set /a WARN_COUNT+=1
    )
)

:: ============================================================
:: SECTION 6 -- Database Table and Row Counts
:: ============================================================
echo.
echo [SECTION 6] Database Tables and Row Counts
echo ------------------------------------------------------------

python "%HELPERS%\check_tables.py" %DB_USER% %DB_PASS% %DB_DSN% "."
if %ERRORLEVEL% EQU 0 (
    set /a PASS_COUNT+=1
) else (
    set /a FAIL_COUNT+=1
)

:: ============================================================
:: SECTION 7 -- DB Layer Unit Tests
:: ============================================================
echo.
echo [SECTION 7] DB Layer Unit Tests (db_test.py)
echo ------------------------------------------------------------

if exist "db_test.py" (
    ver > nul
    python "db_test.py"
    if !ERRORLEVEL! EQU 0 (
        echo   [PASS] All db_test.py tests passed.
        set /a PASS_COUNT+=1
    ) else (
        echo   [FAIL] db_test.py reported failures. See output above.
        set /a FAIL_COUNT+=1
    )
) else (
    echo   [WARN] db_test.py not found -- skipping.
    set /a WARN_COUNT+=1
)

:: ============================================================
:: SECTION 8 -- Flask App Import Check
:: ============================================================
echo.
echo [SECTION 8] Flask Application Import Check
echo ------------------------------------------------------------

python "%HELPERS%\check_flask.py" "."
if %ERRORLEVEL% EQU 0 (
    set /a PASS_COUNT+=1
) else (
    set /a FAIL_COUNT+=1
)

:: ============================================================
:: SECTION 9 -- Active Queue State
:: ============================================================
echo.
echo [SECTION 9] Active Queue State
echo ------------------------------------------------------------

python "%HELPERS%\check_queue.py" "."
if %ERRORLEVEL% EQU 0 (
    set /a PASS_COUNT+=1
) else (
    set /a FAIL_COUNT+=1
)

:: ============================================================
:: FINAL SUMMARY
:: ============================================================
echo.
echo ============================================================
echo   HEALTH CHECK SUMMARY
echo ============================================================
echo   PASSED   : %PASS_COUNT%
echo   FAILED   : %FAIL_COUNT%
echo   WARNINGS : %WARN_COUNT%
echo ============================================================

if %FAIL_COUNT% EQU 0 (
    echo.
    echo   ALL CHECKS PASSED -- Project is ready.
    echo   Run run.bat to start the application.
    echo.
) else (
    echo.
    echo   %FAIL_COUNT% check(s^) FAILED -- fix the issues above before running.
    echo   Common fixes:
    echo     - DB not running  : net start OracleServiceFREE
    echo     - Missing packages: pip install -r requirements.txt
    echo     - No DB tables    : run setup_db.bat
    echo.
)

pause
endlocal
