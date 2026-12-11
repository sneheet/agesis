@echo off
REM ============================================================
REM  AEGIS INTELLIGENCE PLATFORM - one-click launcher
REM  Double-click this before your demo.
REM ============================================================
setlocal

set AEGIS_DIR=%~dp0
set PY=python
set PORT=9000
set VITE_PORT=5173

cd /d "%AEGIS_DIR%"

echo.
echo   AEGIS INTELLIGENCE PLATFORM
echo   ---------------------------
echo.

REM --- start the server if it is not already running ---
netstat -ano | findstr ":%PORT% " >nul 2>&1
if %ERRORLEVEL%==0 (
    echo   [ok] server already running on port %PORT%
) else (
    echo   starting server...
    start "AEGIS Server" "%PY%" -m uvicorn app:app --host 127.0.0.1 --port %PORT% --log-level warning
)

REM --- start Vite dev server (Geo Module) if not already running ---
netstat -ano | findstr ":%VITE_PORT% " >nul 2>&1
if %ERRORLEVEL%==0 (
    echo   [ok] Vite dev server already running on port %VITE_PORT%
) else (
    echo   starting Vite dev server (Geo Module)...
    start "AEGIS Vite Server" cmd /c "npm run dev"
)

REM --- wait for the server to accept connections, max ~30s ---
echo   waiting for server...
for /L %%i in (1,1,30) do (
    curl -s -o nul http://127.0.0.1:%PORT%/api/health 2>nul && goto ready
    timeout /t 1 /nobreak >nul
)
echo.
echo   [!] server did not start in time. Check the AEGIS Server window.
echo.
pause
exit /b 1

:ready
echo   [ok] server online
echo.
echo   Opening browser...
start "" http://127.0.0.1:%PORT%/

echo.
echo   ===================================================
echo    AEGIS is running. Close this window when done.
echo    Browser: http://127.0.0.1:%PORT%/
echo   ===================================================
echo.
timeout /t 3 /nobreak >nul
endlocal
