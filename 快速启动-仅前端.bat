@echo off
chcp 65001 >nul
echo ==========================================
echo    五金进销存系统 - 仅启动前端
echo ==========================================
echo.
echo [提示] 后端服务需要单独启动
echo.

cd /d "%~dp0\frontend"

start "前端服务 - 5173端口" cmd /k "npm run dev"

echo [启动] 前端服务已启动
echo [访问] http://localhost:5173
echo.
echo [提示] 如果后端未启动，请先运行后端服务:
echo        双击运行: 启动系统.bat
echo.
pause
