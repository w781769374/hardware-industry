#!/bin/bash
echo "=== 五金进销存系统 - 快速启动 ==="
echo ""

# Function to check if a port is in use
check_port() {
    local port=$1
    if lsof -Pi :$port -sTCP:LISTEN -t >/dev/null 2>&1 || netstat -tuln 2>/dev/null | grep -q ":$port "; then
        return 0
    else
        return 1
    fi
}

# Check current status
echo "[检查] 检查当前服务状态..."

if check_port 8000; then
    echo "  ✅ 后端服务已在运行 (端口 8000)"
    BACKEND_RUNNING=true
else
    echo "  ❌ 后端服务未运行"
    BACKEND_RUNNING=false
fi

if check_port 5173; then
    echo "  ✅ 前端服务已在运行 (端口 5173)"
    FRONTEND_RUNNING=true
else
    echo "  ❌ 前端服务未运行"
    FRONTEND_RUNNING=false
fi

echo ""

# Start services if needed
if [ "$BACKEND_RUNNING" = false ]; then
    echo "[启动] 正在启动后端服务..."
    cd "$(dirname "$0")/../backend" || exit 1
    python start_server.py &
    BACKEND_PID=$!
    echo "  后端 PID: $BACKEND_PID"
    
    # Wait for backend to start
    echo "  等待后端启动 (5秒)..."
    sleep 5
    
    if check_port 8000; then
        echo "  ✅ 后端服务已成功启动"
    else
        echo "  ❌ 后端服务启动失败，请检查日志"
    fi
    cd - >/dev/null
fi

echo ""

if [ "$FRONTEND_RUNNING" = false ]; then
    echo "[启动] 正在启动前端服务..."
    cd "$(dirname "$0")/../frontend" || exit 1
    npm run dev &
    FRONTEND_PID=$!
    echo "  前端 PID: $FRONTEND_PID"
    
    # Wait for frontend to start
    echo "  等待前端启动 (10秒)..."
    sleep 10
    
    if check_port 5173; then
        echo "  ✅ 前端服务已成功启动"
    else
        echo "  ❌ 前端服务启动失败，请检查日志"
    fi
    cd - >/dev/null
fi

echo ""
echo "=================================="
echo "🎉 系统启动完成！"
echo "=================================="
echo ""
echo "📍 访问地址："
echo "   后端 API 文档: http://localhost:8000/docs"
echo "   前端应用:     http://localhost:5173"
echo ""
echo "💡 提示："
echo "   - 使用 ./启动系统.bat 可以一键启动（Windows）"
echo "   - 使用 ./启动前后端.bat 可以分别启动前后端"
echo ""

# Keep script running if services were started
if [ -n "$BACKEND_PID" ] || [ -n "$FRONTEND_PID" ]; then
    echo "按回车键停止所有服务..."
    read
    
    [ -n "$BACKEND_PID" ] && kill $BACKEND_PID 2>/dev/null
    [ -n "$FRONTEND_PID" ] && kill $FRONTEND_PID 2>/dev/null
    
    echo "服务已停止"
fi
