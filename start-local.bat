@echo off
setlocal

set "ROOT=%~dp0"
set "BACKEND_DIR=%ROOT%backend"
set "FRONTEND_DIR=%ROOT%frontend"
set "FRONTEND_PORT=3000"
set "BACKEND_PORT=8000"

echo ========================================
echo Hardware ERP local startup
echo ========================================
echo.

where python >nul 2>nul
if errorlevel 1 (
  echo [ERROR] Python was not found. Install Python 3.11+ and add it to PATH.
  pause
  exit /b 1
)

where node >nul 2>nul
if errorlevel 1 (
  echo [ERROR] Node.js was not found. Install Node.js and add it to PATH.
  pause
  exit /b 1
)

where npm.cmd >nul 2>nul
if errorlevel 1 (
  echo [ERROR] npm.cmd was not found. Reinstall Node.js or fix PATH.
  pause
  exit /b 1
)

if not exist "%BACKEND_DIR%\start_server.py" (
  echo [ERROR] Cannot find backend startup file: %BACKEND_DIR%\start_server.py
  pause
  exit /b 1
)

if not exist "%FRONTEND_DIR%\package.json" (
  echo [ERROR] Cannot find frontend package file: %FRONTEND_DIR%\package.json
  pause
  exit /b 1
)

if not exist "%FRONTEND_DIR%\node_modules\vite\dist\node\cli.js" (
  echo [INFO] Frontend dependencies are missing or incomplete. Installing with npm ci...
  pushd "%FRONTEND_DIR%"
  call npm.cmd ci --cache .npm-cache
  if errorlevel 1 (
    popd
    echo [ERROR] Frontend dependency installation failed.
    pause
    exit /b 1
  )
  popd
)

echo [INFO] Starting backend on http://localhost:%BACKEND_PORT%
start "Hardware ERP Backend" cmd /k "cd /d ""%BACKEND_DIR%"" && python start_server.py"

echo [INFO] Starting frontend on http://localhost:%FRONTEND_PORT%
start "Hardware ERP Frontend" cmd /k "cd /d ""%FRONTEND_DIR%"" && npm.cmd run dev -- --host 127.0.0.1 --port %FRONTEND_PORT%"

echo.
echo Started. Open:
echo   Frontend: http://localhost:%FRONTEND_PORT%
echo   Backend docs: http://localhost:%BACKEND_PORT%/docs
echo.
pause
