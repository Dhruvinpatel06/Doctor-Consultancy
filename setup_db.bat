@echo off
setlocal EnableDelayedExpansion

:: ============================================================
:: setup_db.bat
:: Doctor Consulting System -- Database Reset and Setup
:: Oracle 23ai Free Edition
::
:: First run  : creates all tables and seeds data
:: Any re-run : DROPS everything and rebuilds from scratch
:: Auto-terminates on success. Pauses only on error.
:: ============================================================

title DCS -- Database Setup

cd /d "%~dp0"
set HELPERS=_db_helpers

set SQLPLUS=sqlplus
set DB_DSN=localhost:1521/FREE

echo.
echo ============================================================
echo   Doctor Consulting System -- Database Reset and Setup
echo   Oracle 23ai Free Edition
echo ============================================================
echo.

:: Prompt the user for credentials
set DB_USER=system
set /p DB_USER=Enter Oracle Database Username (default: system): 
set DB_PASS=nisu47
set /p DB_PASS=Enter Oracle Database Password (default: 1111): 

:: Save credentials for run.bat and check_project.bat
(
echo set DB_USER=!DB_USER!
echo set DB_PASS=!DB_PASS!
echo set DB_DSN=!DB_DSN!
) > "%HELPERS%\db_env.bat"

echo.
echo   User : %DB_USER%
echo   DSN  : %DB_DSN%
echo   Dir  : %SCRIPT_DIR%
echo ============================================================
echo.

:: ============================================================
:: STEP 1: Locate sqlplus
:: ============================================================
echo [STEP 1/6] Locating SQL*Plus...

where sqlplus >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    echo          Found sqlplus in PATH.
    goto :check_files
)

for %%P in (
    "C:\app\%USERNAME%\product\26ai\dbhomeFree\bin\sqlplus.exe"
    "C:\app\%USERNAME%\product\23ai\dbhomeFree\bin\sqlplus.exe"
    "C:\app\%USERNAME%\product\23c\dbhomeFree\bin\sqlplus.exe"
    "C:\app\oracle\product\23ai\dbhomeFree\bin\sqlplus.exe"
    "C:\app\oracle\product\23c\dbhomeFree\bin\sqlplus.exe"
) do (
    if exist %%P (
        set SQLPLUS=%%P
        echo          Found: %%P
        goto :check_files
    )
)

echo   [ERROR] sqlplus.exe not found.
goto :error_exit

:: ============================================================
:: STEP 2: Verify SQL files and helper scripts exist
:: ============================================================
:check_files
echo.
echo [STEP 2/6] Checking required files...

if not exist "hospital_schema.sql" (
    echo   [ERROR] hospital_schema.sql not found.
    goto :error_exit
)
echo          hospital_schema.sql        OK

if not exist "insert_sample_data.sql" (
    echo   [ERROR] insert_sample_data.sql not found.
    goto :error_exit
)
echo          insert_sample_data.sql     OK

if not exist "%HELPERS%\test_conn.py" (
    echo   [ERROR] _db_helpers\test_conn.py not found.
    goto :error_exit
)
if not exist "%HELPERS%\verify_schema.py" (
    echo   [ERROR] _db_helpers\verify_schema.py not found.
    goto :error_exit
)
if not exist "%HELPERS%\verify_data.py" (
    echo   [ERROR] _db_helpers\verify_data.py not found.
    goto :error_exit
)
if not exist "%HELPERS%\final_check.py" (
    echo   [ERROR] _db_helpers\final_check.py not found.
    goto :error_exit
)
echo          _db_helpers scripts        OK

:: ============================================================
:: STEP 3: Test DB connection
:: ============================================================
echo.
echo [STEP 3/6] Testing database connection...

python "%HELPERS%\test_conn.py" "!DB_USER!" "!DB_PASS!" "!DB_DSN!"
if !ERRORLEVEL! NEQ 0 (
    echo.
    echo   Check:
    echo     1. OracleServiceFREE is running         (services.msc^)
    echo     2. OracleOraDB23Home1TNSListener running (services.msc^)
    echo     3. Credentials: !DB_USER! / !DB_PASS!
    echo     4. DSN: !DB_DSN!
    echo.
    goto :error_exit
)

:: ============================================================
:: STEP 4: Run hospital_schema.sql
:: NOTE: ERRORLEVEL not checked — SQL*Plus returns non-zero
::       on SP2 warnings even when DDL succeeds. We verify
::       success via Python query in step 4b instead.
:: ============================================================
echo.
echo [STEP 4/6] Executing hospital_schema.sql...
echo          Drops all existing tables and recreates them fresh.
echo.

"%SQLPLUS%" -S "!DB_USER!/!DB_PASS!@!DB_DSN!" @hospital_schema.sql

echo.
echo          Verifying schema creation...
python "%HELPERS%\verify_schema.py" "!DB_USER!" "!DB_PASS!" "!DB_DSN!"
if !ERRORLEVEL! NEQ 0 (
    echo   Schema verification failed. Check SQL*Plus output above.
    goto :error_exit
)

:: ============================================================
:: STEP 5: Run insert_sample_data.sql
:: ============================================================
echo.
echo [STEP 5/6] Executing insert_sample_data.sql...
echo.

"%SQLPLUS%" -S "!DB_USER!/!DB_PASS!@!DB_DSN!" @insert_sample_data.sql

echo.
echo          Verifying seed data...
python "%HELPERS%\verify_data.py" "!DB_USER!" "!DB_PASS!" "!DB_DSN!"
if !ERRORLEVEL! NEQ 0 (
    echo   Seed data verification failed. Check SQL*Plus output above.
    goto :error_exit
)

:: ============================================================
:: STEP 6: Final check
:: ============================================================
echo.
echo [STEP 6/6] Final verification...
echo.

python "%HELPERS%\final_check.py" "!DB_USER!" "!DB_PASS!" "!DB_DSN!"
if !ERRORLEVEL! NEQ 0 (
    echo   Final check failed.
    goto :error_exit
)

:: ============================================================
:: SUCCESS
:: ============================================================
echo.
echo ============================================================
echo   DATABASE SETUP COMPLETE
echo ============================================================
echo   Tables   : 11 created (fresh)
echo   Sequences: 5 created
echo   Rows     : DEPT=3 DOC=4 REC=1 PHA=1 PAT=6 APPT=8
echo              MED=8 PRESC=5 MREC=5 BILL=5 PD=8
echo ============================================================
echo.
echo   Next: run check_project.bat  then  run.bat
echo.
timeout /t 3 /nobreak >nul
endlocal
exit /b 0

:: ============================================================
:: ERROR EXIT
:: ============================================================
:error_exit
echo.
pause
endlocal
exit /b 1
