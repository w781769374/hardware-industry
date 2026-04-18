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

---

## Phase 2: 数据层和 API 开发 (M2)

#### Task 3: 创建 Pydantic Schemas

**目标**: 创建数据验证和序列化的 Pydantic Schema

**Files:**
- Create: `backend/app/schemas/__init__.py`
- Create: `backend/app/schemas/base.py`
- Create: `backend/app/schemas/customer.py`
- Create: `backend/app/schemas/product.py`
- Create: `backend/app/schemas/supplier.py`
- Create: `backend/app/schemas/delivery_order.py`
- Create: `backend/app/schemas/statement.py`
- Create: `backend/app/schemas/inventory.py`

**Steps:**
- [ ] **Step 1: 创建基础 Schema**
  - `BaseSchema`: 包含 id, created_at, updated_at
  - `BaseCreateSchema`: 用于创建操作的基类
  - `BaseUpdateSchema`: 用于更新操作的基类

- [ ] **Step 2: 创建 Customer Schema**
  - `CustomerBase`: 客户基础字段
  - `CustomerCreate`: 创建客户
  - `CustomerUpdate`: 更新客户
  - `CustomerInDB`: 数据库中的客户
  - `CustomerResponse`: 客户响应

- [ ] **Step 3: 创建 Product Schema**
  - `ProductBase`: 产品基础字段
  - `ProductCreate`, `ProductUpdate`, `ProductResponse`

- [ ] **Step 4: 创建 Supplier Schema**
  - `SupplierBase`: 供应商基础字段
  - `SupplierCreate`, `SupplierUpdate`, `SupplierResponse`

- [ ] **Step 5: 创建 DeliveryOrder Schema**
  - `DeliveryOrderItemBase`: 送货单明细
  - `DeliveryOrderItemCreate`, `DeliveryOrderItemResponse`
  - `DeliveryOrderBase`: 送货单基础
  - `DeliveryOrderCreate`, `DeliveryOrderUpdate`, `DeliveryOrderResponse`
  - `DeliveryOrderWithItems`: 包含明细的送货单

- [ ] **Step 6: 创建 Statement Schema**
  - `StatementBase`: 对账单基础
  - `StatementCreate`, `StatementUpdate`, `StatementResponse`

- [ ] **Step 7: 创建 Inventory Schema**
  - `InventoryBase`: 库存基础
  - `InventoryCreate`, `InventoryUpdate`, `InventoryResponse`

---

#### Task 4: 创建 API Routes

**目标**: 创建 FastAPI 路由端点

**Files:**
- Create: `backend/app/api/__init__.py`
- Create: `backend/app/api/deps.py` (依赖注入)
- Create: `backend/app/api/customers.py`
- Create: `backend/app/api/products.py`
- Create: `backend/app/api/suppliers.py`
- Create: `backend/app/api/delivery_orders.py`
- Create: `backend/app/api/statements.py`
- Create: `backend/app/api/inventory.py`
- Create: `backend/app/api/ledger.py`

**Steps:**
- [ ] **Step 1: 创建依赖注入模块 (`api/deps.py`)**
  - `get_db()`: 获取数据库会话
  - `get_current_user()`: 获取当前用户（预留）

- [ ] **Step 2: 创建 Customers API**
  - `GET /api/customers`: 获取客户列表（支持分页、搜索）
  - `POST /api/customers`: 创建客户
  - `GET /api/customers/{id}`: 获取客户详情
  - `PUT /api/customers/{id}`: 更新客户
  - `DELETE /api/customers/{id}`: 删除客户
  - `GET /api/customers/search`: 搜索客户（自动补全）

- [ ] **Step 3: 创建 Products API**
  - `GET /api/products`: 获取产品列表
  - `POST /api/products`: 创建产品
  - `GET /api/products/{id}`: 获取产品详情
  - `PUT /api/products/{id}`: 更新产品
  - `DELETE /api/products/{id}`: 删除产品
  - `GET /api/products/search`: 搜索产品

- [ ] **Step 4: 创建 Suppliers API**
  - `GET /api/suppliers`: 获取供应商列表
  - `POST /api/suppliers`: 创建供应商
  - `GET /api/suppliers/{id}`: 获取供应商详情
  - `PUT /api/suppliers/{id}`: 更新供应商
  - `DELETE /api/suppliers/{id}`: 删除供应商

- [ ] **Step 5: 创建 Delivery Orders API**
  - `GET /api/delivery-orders`: 获取送货单列表
  - `POST /api/delivery-orders`: 创建送货单
  - `GET /api/delivery-orders/{id}`: 获取送货单详情
  - `PUT /api/delivery-orders/{id}`: 更新送货单
  - `DELETE /api/delivery-orders/{id}`: 删除送货单
  - `POST /api/delivery-orders/{id}/submit`: 提交送货单
  - `GET /api/delivery-orders/customer/{customer_id}`: 获取客户的送货单

- [ ] **Step 6: 创建 Statements API**
  - `GET /api/statements`: 获取对账单列表
  - `POST /api/statements`: 创建对账单
  - `GET /api/statements/{id}`: 获取对账单详情
  - `PUT /api/statements/{id}`: 更新对账单
  - `DELETE /api/statements/{id}`: 删除对账单
  - `POST /api/statements/{id}/export-excel`: 导出 Excel 对账单
  - `POST /api/statements/preview`: 预览对账单

- [ ] **Step 7: 创建 Inventory API**
  - `GET /api/inventory`: 获取库存列表
  - `POST /api/inventory`: 创建库存记录
  - `GET /api/inventory/{id}`: 获取库存详情
  - `PUT /api/inventory/{id}`: 更新库存
  - `GET /api/inventory/product/{product_id}`: 获取产品库存
  - `GET /api/inventory/low-stock`: 获取低库存预警

- [ ] **Step 8: 创建 Ledger API (往来账)**
  - `GET /api/ledger/summary`: 获取客户欠款总览
  - `GET /api/ledger/{customer_id}`: 获取单个客户往来账明细
  - `GET /api/ledger/export`: 导出往来账 Excel

---

## Phase 3: 业务逻辑实现 (M3)

#### Task 5: 创建业务逻辑 Services

**目标**: 实现业务逻辑层，包括复杂的业务规则处理

**Files:**
- Create: `backend/app/services/__init__.py`
- Create: `backend/app/services/customer_service.py`
- Create: `backend/app/services/delivery_order_service.py`
- Create: `backend/app/services/statement_service.py`
- Create: `backend/app/services/inventory_service.py`
- Create: `backend/app/services/ledger_service.py`
- Create: `backend/app/services/excel_service.py`

**Steps:**
- [ ] **Step 1: 创建 Customer Service**
  - 客户 CRUD 操作
  - 客户搜索和筛选
  - 客户统计信息

- [ ] **Step 2: 创建 DeliveryOrder Service**
  - 送货单 CRUD 操作
  - 送货单状态管理
  - 送货单号自动生成
  - 送货单明细处理

- [ ] **Step 3: 创建 Statement Service**
  - 对账单生成逻辑
  - 按月筛选送货单
  - 对账单状态管理

- [ ] **Step 4: 创建 Inventory Service**
  - 库存 CRUD 操作
  - 库存更新逻辑
  - 低库存预警

- [ ] **Step 5: 创建 Ledger Service**
  - 往来账计算逻辑
  - 期初/本期/期末欠款计算
  - 客户欠款排序

- [ ] **Step 6: 创建 Excel Service**
  - 对账单 Excel 导出
  - 往来账 Excel 导出
  - Excel 样式设置

---

## Phase 4: 完善和优化 (M4)

#### Task 6: 添加测试和文档

**Files:**
- Create: `backend/tests/__init__.py`
- Create: `backend/tests/conftest.py`
- Create: `backend/tests/test_customers.py`
- Create: `backend/tests/test_delivery_orders.py`
- Create: `backend/tests/test_statements.py`

**Steps:**
- [ ] **Step 1: 配置测试环境**
  - 创建 pytest 配置
  - 创建测试数据库配置
  - 创建 fixtures

- [ ] **Step 2: 编写 API 测试**
  - 客户 API 测试
  - 送货单 API 测试
  - 对账单 API 测试

---

#### Task 7: 项目部署配置

**Files:**
- Create: `backend/.dockerignore`
- Create: `.github/workflows/ci.yml`

**Steps:**
- [ ] **Step 1: 完善 Docker 配置**
  - 优化 Dockerfile
  - 创建 .dockerignore
  - 配置 docker-compose 生产环境

- [ ] **Step 2: 创建 CI/CD 配置**
  - 创建 GitHub Actions 工作流
  - 配置自动化测试
  - 配置自动化部署

---

## 总体进度追踪

### 已完成 ✅
- [x] Task 1: 项目初始化和基础配置
- [x] Task 2: 创建数据库模型

### 待完成 📝
- [ ] Task 3: 创建 Pydantic Schemas
- [ ] Task 4: 创建 API Routes
- [ ] Task 5: 创建业务逻辑 Services
- [ ] Task 6: 添加测试和文档
- [ ] Task 7: 项目部署配置

---

**总计**: 7 个任务 | 已完成: 2 个 | 待完成: 5 个