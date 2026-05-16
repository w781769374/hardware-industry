# QA Testing 修复指南

## 问题诊断

### 1. Browse 二进制文件缺失
- 位置：`~/.claude/skills/gstack/browse/dist/browse.exe`
- 状态：❌ 不存在（目录为空）
- 原因：需要从源代码构建

### 2. 本地服务器未运行
- 后端 (localhost:8000): ❌ 未运行
- 前端 (localhost:5173): ❌ 未运行

---

## 修复步骤

### 步骤 1: 构建 Browse 二进制文件（可选）

**方式 A: 使用 Bun（推荐，如果已安装）**
```bash
cd ~/.claude/skills/gstack/browse
bun install
bun run build
```

**方式 B: 使用 npm**
```bash
cd ~/.claude/skills/gstack/browse
npm install
npm run build
```

**方式 C: 跳过构建**
如果只需要本地 QA 测试，可以直接手动启动服务器并使用浏览器进行测试。

---

### 步骤 2: 启动后端服务

**方式 A: 使用启动脚本（推荐）**
```bash
# 在项目根目录
./启动前后端.bat
```

**方式 B: 手动启动**
```bash
cd backend
python start_server.py
```

验证后端是否启动成功：
```bash
curl http://localhost:8000/docs
```

---

### 步骤 3: 启动前端服务

**方式 A: 使用启动脚本（推荐）**
```bash
./启动系统.bat
```

**方式 B: 手动启动**
```bash
cd frontend
npm run dev
```

验证前端是否启动成功：
```bash
curl http://localhost:5173
```

---

### 步骤 4: 重新运行 QA 测试

一旦服务器都启动成功，重新运行：
```bash
/qa
```

---

## 快速修复脚本

创建一个一键修复脚本：

```bash
#!/bin/bash
# fix-and-start.sh

echo "=== 五金进销存系统 - 快速启动 ==="

# Start backend
echo "[1/2] 启动后端服务..."
cd backend
python start_server.py &
BACKEND_PID=$!
echo "后端 PID: $BACKEND_PID"

# Wait for backend
echo "等待后端启动..."
sleep 5

# Start frontend
echo "[2/2] 启动前端服务..."
cd ../frontend
npm run dev &
FRONTEND_PID=$!
echo "前端 PID: $FRONTEND_PID"

echo ""
echo "=== 服务已启动 ==="
echo "后端: http://localhost:8000/docs"
echo "前端: http://localhost:5173"
echo ""
echo "按回车键停止所有服务..."
read

kill $BACKEND_PID $FRONTEND_PID 2>/dev/null
echo "服务已停止"
```

---

## 验证清单

修复完成后，确认以下检查项：

- [ ] Browse 二进制文件已构建（或决定跳过）
- [ ] 后端服务运行在 http://localhost:8000
- [ ] 前端服务运行在 http://localhost:5173
- [ ] QA 测试成功完成
- [ ] 报告已生成

---

*修复指南生成时间: $(date)*
*项目: 五金进销存管理系统*
