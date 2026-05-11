@echo off
chcp 65001 >nul
echo ==========================================
echo    五金进销存管理系统 - 完整启动脚本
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

REM 检查Node.js
node --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未找到Node.js，请确保Node.js已安装并添加到PATH
    pause
    exit /b 1
)

echo [检查] Python版本: & python --version
echo [检查] Node.js版本: & node --version
echo.

REM 启动后端服务
echo [启动] 正在启动后端服务...
cd backend
start "后端服务 - 8000端口" cmd /k "python start_server.py"
cd ..

echo [等待] 等待后端服务启动 (3秒)...
timeout /t 3 /nobreak >nul

REM 启动前端服务
echo.
echo [启动] 正在启动前端服务...
cd frontend
start "前端服务 - 5173端口" cmd /k "npm run dev"
cd ..

echo.
echo [等待] 等待前端服务启动 (5秒)...
timeout /t 5 /nobreak >nul
echo.

echo ==========================================
echo    服务启动完成！
echo ==========================================
echo.
echo [访问] 前台界面: http://localhost:5173
echo [访问] API文档:  http://localhost:8000/docs
echo [访问] 健康检查: http://localhost:8000/health
echo.
echo ==========================================
echo    功能一览
echo ==========================================
echo.
echo [客户管理]      客户列表、新增、编辑、删除
echo [送货单管理]    送货单录入、提交、确认、取消
echo [对账单管理]    对账单生成、导出Excel、状态流转
echo [商品管理]      商品目录、库存管理
echo [往来账]        客户欠款总览、明细查询
echo.
echo ==========================================
echo    快速体验流程
echo ==========================================
echo.
echo 1. 打开 http://localhost:5173 进入系统
echo 2. 点击"客户管理" - 创建新客户
echo 3. 点击"送货单管理" - 创建送货单
echo 4. 点击"对账单管理" - 生成对账单
echo 5. 在对账单详情页 - 确认、发送、结算、导出Excel
echo.
echo ==========================================
echo    停止服务
echo ==========================================
echo.
echo 关闭弹出的两个命令窗口即可停止服务
echo.

pause
