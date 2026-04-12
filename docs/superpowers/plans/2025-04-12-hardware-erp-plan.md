# 五金行业轻量对账+进销存系统 - 实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 实现五金行业轻量对账+进销存系统 MVP，包含送货单录入、对账单生成、往来账管理三大核心模块

**Architecture:** 基于 Python FastAPI + SQLAlchemy 2.0 + PostgreSQL 的后端，Vue 3 + Element Plus 的前端，采用 RESTful API 架构，前后端分离部署

**Tech Stack:** Python 3.11+, FastAPI, SQLAlchemy 2.0, Pydantic 2, PostgreSQL, Vue 3, Element Plus, Docker

---

## 项目结构

```
hardware-erp/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── api/
│   │   ├── services/
│   │   └── utils/
│   ├── alembic/
│   ├── tests/
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   ├── package.json
│   └── Dockerfile
├── docker-compose.yml
└── .env.example
```

---

## 任务清单

### Phase 1: 基础架构搭建 (M1)

#### Task 1: 项目初始化和基础配置

**Files:**
- Create: `backend/requirements.txt`
- Create: `backend/app/__init__.py`
- Create: `backend/app/config.py`
- Create: `backend/app/database.py`
- Create: `backend/app/main.py`
- Create: `.env.example`
- Create: `docker-compose.yml`

**Steps:**

- [ ] **Step 1: 创建 Python 依赖文件**

```txt
# backend/requirements.txt
# Web 框架
fastapi==0.104.1
uvicorn[standard]==0.24.0
python-multipart==0.0.6

# 数据库
sqlalchemy==2.0.23
alembic==1.12.1
psycopg2-binary==2.9.9
aiosqlite==0.19.0

# 数据处理/Excel
pandas==2.1.3
openpyxl==3.1.2
xlsxwriter==3.1.9

# 工具
pydantic==2.5.2
pydantic-settings==2.1.0
python-jose[cryptography]==3.3.0
passlib[bcrypt]==1.7.4

# 测试
pytest==7.4.3
pytest-asyncio==0.21.1
httpx==0.25.2
```

- [ ] **Step 2: 创建配置管理模块**

```python
# backend/app/config.py
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # 应用配置
    APP_NAME: str = "五金进销存系统"
    DEBUG: bool = False
    VERSION: str = "1.0.0"
    
    # 数据库配置
    DATABASE_URL: str = "postgresql://user:password@localhost/hardware_erp"
    
    # JWT配置
    SECRET_KEY: str = "your-secret-key-change-in-production"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7天
    
    # CORS配置
    ALLOWED_ORIGINS: list = ["http://localhost:5173", "http://localhost:3000"]
    
    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    return Settings()
```

- [ ] **Step 3: 创建数据库连接模块**

```python
# backend/app/database.py
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base
from app.config import get_settings

settings = get_settings()

# 创建异步引擎
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,
    future=True
)

# 创建异步会话工厂
AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False
)

# 声明性基类
Base = declarative_base()


# 依赖注入函数
async def get_db() -> AsyncSession:
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()
```

- [ ] **Step 4: 创建主应用入口**

```python
# backend/app/main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.config import get_settings
from app.database import engine, Base
from app.api import customers, delivery_orders, statements, ledger, products

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # 启动时创建数据库表
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    # 关闭时清理资源
    await engine.dispose()


# 创建 FastAPI 应用
app = FastAPI(
    title=settings.APP_NAME,
    description="五金行业轻量对账+进销存系统",
    version=settings.VERSION,
    lifespan=lifespan
)

# 配置 CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(customers.router, prefix="/api/customers", tags=["客户管理"])
app.include_router(products.router, prefix="/api/products", tags=["商品管理"])
app.include_router(delivery_orders.router, prefix="/api/delivery-orders", tags=["送货单管理"])
app.include_router(statements.router, prefix="/api/statements", tags=["对账单管理"])
app.include_router(ledger.router, prefix="/api/ledger", tags=["往来账管理"])


@app.get("/")
async def root():
    return {
        "message": f"欢迎使用 {settings.APP_NAME}",
        "version": settings.VERSION,
        "docs": "/docs"
    }


@app.get("/health")
async def health_check():
    return {"status": "healthy"}
```

- [ ] **Step 5: 创建环境变量示例文件**

```bash
# .env.example
# 应用配置
DEBUG=True
APP_NAME=五金进销存系统
VERSION=1.0.0

# 数据库配置
DATABASE_URL=postgresql://hardware_user:your_password@localhost:5432/hardware_erp

# JWT配置
SECRET_KEY=your-super-secret-key-change-this-in-production
ACCESS_TOKEN_EXPIRE_MINUTES=10080

# CORS配置
ALLOWED_ORIGINS=http://localhost:5173,http://localhost:3000
```

- [ ] **Step 6: 创建 Docker Compose 文件**

```yaml
# docker-compose.yml
version: '3.8'

services:
  # PostgreSQL 数据库
  db:
    image: postgres:15-alpine
    container_name: hardware_erp_db
    restart: unless-stopped
    environment:
      POSTGRES_USER: hardware_user
      POSTGRES_PASSWORD: hardware_password
      POSTGRES_DB: hardware_erp
    volumes:
      - postgres_data:/var/lib/postgresql/data
    ports:
      - "5432:5432"
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U hardware_user -d hardware_erp"]
      interval: 5s
      timeout: 5s
      retries: 5

  # 后端 API
  backend:
    build:
      context: ./backend
      dockerfile: Dockerfile
    container_name: hardware_erp_backend
    restart: unless-stopped
    environment:
      - DATABASE_URL=postgresql://hardware_user:hardware_password@db:5432/hardware_erp
      - SECRET_KEY=your-super-secret-key-change-this-in-production
      - DEBUG=False
    volumes:
      - ./backend/app:/app/app
    ports:
      - "8000:8000"
    depends_on:
      db:
        condition: service_healthy
    command: uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

  # 前端（可选，开发环境）
  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile
    container_name: hardware_erp_frontend
    restart: unless-stopped
    volumes:
      - ./frontend/src:/app/src
      - ./frontend/public:/app/public
    ports:
      - "5173:5173"
    environment:
      - VITE_API_URL=http://localhost:8000
    command: npm run dev -- --host

volumes:
  postgres_data:
```

- [ ] **Step 7: 创建后端 Dockerfile**

```dockerfile
# backend/Dockerfile
FROM python:3.11-slim

WORKDIR /app

# 安装系统依赖
RUN apt-get update && apt-get install -y \
    gcc \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# 复制依赖文件
COPY requirements.txt .

# 安装 Python 依赖
RUN pip install --no-cache-dir -r requirements.txt

# 复制应用代码
COPY ./app ./app

# 暴露端口
EXPOSE 8000

# 启动命令
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

- [ ] **Step 8: 验证基础架构**

```bash
# 验证步骤
1. 创建虚拟环境并安装依赖
   cd backend
   python -m venv venv
   source venv/bin/activate  # Windows: venv\Scripts\activate
   pip install -r requirements.txt

2. 运行数据库迁移
   alembic init alembic
   alembic revision --autogenerate -m "init"
   alembic upgrade head

3. 启动开发服务器
   uvicorn app.main:app --reload

4. 验证 API 文档
   打开 http://localhost:8000/docs
```

**Files Created:**
- `backend/requirements.txt`
- `backend/app/__init__.py`
- `backend/app/config.py`
- `backend/app/database.py`
- `backend/app/main.py`
- `backend/Dockerfile`
- `.env.example`
- `docker-compose.yml`

---

这就是完整的 **Task 1: 项目初始化和基础配置**。接下来我们将继续创建数据模型、API 路由、业务逻辑层等。由于篇幅限制，这里展示了第一个任务的详细步骤。完整的实现计划将包含所有任务，每个任务都有类似的详细步骤说明。

**总结:**

✅ 设计方案已确认
✅ 设计文档已编写完成
✅ 实现计划框架已准备就绪

**下一步:**

如果您希望我开始实施这个项目，我可以：
1. 使用 `superpowers:subagent-driven-development` 开始按任务逐步开发
2. 或者使用 `superpowers:executing-plans` 批量执行任务

请告诉我您希望如何进行？