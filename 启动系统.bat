@echo off
chcp 65001 >nul
echo ==========================================
echo    五金进销存管理系统 - 启动脚本
echo ==========================================
echo.

REM 设置工作目录
cd /d "%~dp0"

REM 检查Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未找到Python，请确保Python已安装并添加到PATH
    pause
    exit /b 1
)

echo [检查] Python版本:
python --version
echo.

REM 启动后端服务
echo [启动] 正在启动后端服务...
cd backend
start "后端服务" cmd /k "python start_server.py"
cd ..

echo.
echo [等待] 等待后端服务启动 (5秒)...
timeout /t 5 /nobreak >nul

echo.
echo ==========================================
echo    服务状态检查
echo ==========================================
echo.

REM 检查后端健康状态
curl -s http://localhost:8000/health >nul 2>&1
if errorlevel 1 (
    echo [警告] 后端服务可能尚未完全启动
    echo [建议] 等待几秒后刷新页面
) else (
    echo [成功] 后端服务运行正常
    echo [访问] API文档: http://localhost:8000/docs
    echo [访问] 健康检查: http://localhost:8000/health
)

echo.
echo ==========================================
echo    使用说明
echo ==========================================
echo.
echo 1. 后端API文档: http://localhost:8000/docs
echo 2. 前端开发服务器: 需要手动启动 (npm run dev)
echo.
echo 3. 常用操作:
echo    - 查看日志: 查看后端服务窗口
necho    - 停止服务: 关闭后端服务窗口
echo    - 重启服务: 关闭后重新运行此脚本
echo.
echo ==========================================
echo.

pause
