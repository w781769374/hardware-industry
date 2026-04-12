# 五金行业轻量对账+进销存系统 - 设计文档

**版本**: V1.0  
**日期**: 2025-04-12  
**状态**: 已确认  

---

## 1. 项目概述

### 1.1 项目定位

| 维度 | 说明 |
|------|------|
| **目标客户** | 小微型五金商家（夫妻店、3-5人，月流水10-50万） |
| **部署方式** | SaaS为主，支持本地部署（Docker一键部署），数据可导出备份 |
| **核心目标** | 摆脱Excel手工录入，快速生成对账单，清晰管理客户往来账 |

### 1.2 用户画像

**典型用户**:
- 老张五金店老板，50岁，夫妻店+2个工人
- 每天手工填写送货单，月底手工整理Excel对账单
- 客户欠款靠脑子记，经常漏记、错记
- 不会用复杂的ERP软件，需要简单好用的工具

**核心痛点**:
1. 手工录入送货单效率低、易出错
2. 月底整理对账单耗时耗力
3. 不知道客户欠了多少钱，催款没有依据
4. Excel文件满天飞，找不到历史记录

### 1.3 成功指标

| 指标 | 目标值 |
|------|--------|
| 送货单录入时间 | 从5分钟/单降到1分钟/单 |
| 对账单生成时间 | 从2小时/月降到5分钟/月 |
| 客户欠款查询 | 从翻账本到3秒内查到 |
| 用户满意度 | NPS > 50 |

---

## 2. 功能设计

### 2.1 功能范围

#### 第一版包含（MVP）

| 模块 | 功能 |
|------|------|
| **送货单录入** | 客户选择、商品明细录入、历史记录复用、保存/提交 |
| **对账单生成** | 按月筛选、明细展示、多选/取消、Excel导出 |
| **往来账管理** | 客户欠款总览、期初/本期/期末账务、欠款优先排序 |
| **基础管理** | 客户管理、商品管理、个人设置 |

#### 第一版不做

| 功能 | 原因 |
|------|------|
| 多仓库管理 | 只支持单一仓库，后续再扩展 |
| 生产/组装 | 来料加工、配件组装，第一版只管理成品 |
| 复杂权限 | 只区分老板/员工，不设置复杂角色 |
| 物流跟踪 | 只记录发货，不跟踪在途、签收 |
| 客户分级/会员 | 只保留基础联系方式 |
| 库存预警/采购建议 | 后续版本 |

### 2.2 核心功能详细设计

#### 2.2.1 送货单录入

**页面布局**: 紧凑布局（单页完成）

**主要元素**:
- 客户名称（下拉选择+自动补全）
- 送货日期（日期选择器，默认今天）
- 送货单号（自动生成，格式：年月日+序号，如 20250412001）
- 商品明细表格（品名、规格、单位、数量、单价、金额）
- 备注（多行文本）
- 本单金额（自动计算，大字体显示）
- 操作按钮：保存草稿、确认保存

**交互逻辑**:
- 选择客户时自动带出客户信息（联系人、电话、地址）
- 输入商品名称时提示历史商品
- 输入数量和单价自动计算金额
- 金额自动汇总显示本单合计

#### 2.2.2 对账单生成

**页面布局**: 查询条件 + 统计卡片 + 明细表格

**主要元素**:
- 筛选条件：
  - 客户名称（下拉选择）
  - 起始日期/截止日期（月份选择，默认本月）
  - 查询按钮、导出Excel按钮
- 统计卡片：
  - 送货单数量
  - 商品总数
  - 对账金额
- 明细表格：
  - 每列：选择框、序号、送货日期、送货单号、商品名称、数量、单价、金额
  - 支持多选/全选
  - 送货单号可点击查看详情

**交互逻辑**:
- 选择客户和日期范围后点击查询
- 查询结果显示符合条件的送货单明细
- 用户可以勾选/取消要包含在对账单中的记录
- 点击"导出Excel"生成对账单文件

**Excel对账单格式**:
- 表头：对账单、客户名称、对账期间
- 表格列：序号、日期、单号、品名、规格、单位、数量、单价、金额
- 表尾：合计金额（大写）、备注、双方确认签字栏

#### 2.2.3 往来账管理

**页面布局**: 统计卡片 + 查询栏 + 客户欠款表格

**主要元素**:
- 统计卡片（顶部）：
  - 客户总数
  - 欠款客户数
  - 应收总额
  - 本月已收
- 查询栏：
  - 搜索客户（输入框）
  - 欠款状态（下拉：全部/有欠款/无欠款）
  - 查询按钮、导出按钮
- 客户欠款表格：
  - 客户名称（含联系人、电话）
  - 期初欠款
  - 本月应收
  - 本月已收
  - 期末欠款（红色高亮）
  - 操作（明细、对账按钮）

**交互逻辑**:
- 表格按期末欠款金额从大到小排序（欠款最多的客户排前面）
- 点击"明细"查看该客户的历史交易记录
- 点击"对账"跳转到对账单生成页面（自动选中该客户）
- 支持按客户名称搜索和欠款状态筛选

### 2.3 数据模型设计

#### 2.3.1 核心实体

```python
# 客户 (Customer)
class Customer:
    id: int
    name: str              # 客户名称
    contact: str           # 联系人
    phone: str             # 电话
    address: str           # 地址
    tax_no: str            # 税号（可选）
    created_at: datetime
    updated_at: datetime

# 商品 (Product)
class Product:
    id: int
    name: str              # 品名
    spec: str              # 规格
    unit: str              # 单位（PCS、套、公斤等）
    price_inclusive: Decimal   # 含税单价
    price_exclusive: Decimal   # 不含税单价
    created_at: datetime
    updated_at: datetime

# 送货单 (DeliveryOrder)
class DeliveryOrder:
    id: int
    order_no: str          # 送货单号（自动生成）
    customer_id: int       # 客户ID
    order_date: date       # 送货日期
    total_amount: Decimal  # 合计金额
    remark: str            # 备注
    status: str            # 状态（draft/saved）
    created_at: datetime
    updated_at: datetime

# 送货单明细 (DeliveryOrderItem)
class DeliveryOrderItem:
    id: int
    order_id: int          # 送货单ID
    product_name: str      # 品名（直接存储，允许历史记录）
    spec: str              # 规格
    unit: str              # 单位
    quantity: int          # 数量
    price: Decimal         # 单价
    amount: Decimal        # 金额

# 收款记录 (Payment)
class Payment:
    id: int
    customer_id: int       # 客户ID
    payment_date: date     # 收款日期
    amount: Decimal        # 收款金额
    payment_method: str    # 收款方式（现金/转账/微信/支付宝）
    remark: str            # 备注
    created_at: datetime
```

### 2.4 API 接口设计

#### 2.4.1 核心接口

```python
# 客户管理
GET    /api/customers              # 获取客户列表
POST   /api/customers              # 创建客户
GET    /api/customers/{id}         # 获取客户详情
PUT    /api/customers/{id}         # 更新客户
DELETE /api/customers/{id}         # 删除客户
GET    /api/customers/search       # 搜索客户（自动补全）

# 送货单管理
GET    /api/delivery-orders              # 获取送货单列表
POST   /api/delivery-orders              # 创建送货单
GET    /api/delivery-orders/{id}         # 获取送货单详情
PUT    /api/delivery-orders/{id}         # 更新送货单
DELETE /api/delivery-orders/{id}         # 删除送货单
POST   /api/delivery-orders/{id}/submit  # 提交送货单（确认保存）

# 对账单生成
GET    /api/statements/preview          # 预览对账单（查询条件）
POST   /api/statements/export-excel      # 导出Excel对账单
GET    /api/statements/print             # 打印对账单（返回HTML/PDF）

# 往来账管理
GET    /api/ledger/summary              # 获取客户欠款总览
GET    /api/ledger/{customer_id}        # 获取单个客户往来账明细
GET    /api/ledger/export               # 导出往来账Excel

# 商品管理
GET    /api/products              # 获取商品列表
POST   /api/products              # 创建商品
PUT    /api/products/{id}         # 更新商品
DELETE /api/products/{id}         # 删除商品
GET    /api/products/search     # 搜索商品（自动补全）

# 收款管理
GET    /api/payments              # 获取收款记录列表
POST   /api/payments              # 创建收款记录
PUT    /api/payments/{id}         # 更新收款记录
DELETE /api/payments/{id}         # 删除收款记录
```

---

## 3. 技术架构

### 3.1 技术栈

| 层级 | 技术选型 | 说明 |
|------|----------|------|
| **前端** | Vue 3 + Element Plus | 组件丰富，文档完善，适合后台管理系统 |
| **后端** | Python + FastAPI | 高性能、自动API文档、类型提示、异步支持 |
| **ORM** | SQLAlchemy 2.0 | Python最强大的ORM，支持异步、类型提示 |
| **数据库** | PostgreSQL (SaaS) / SQLite (本地版) | PG功能强大；SQLite零配置适合本地 |
| **Excel处理** | Pandas + OpenPyXL | Python数据处理黄金组合 |
| **部署** | Docker + Docker Compose | 一键部署，支持SaaS和本地两种模式 |

### 3.2 项目结构

```
hardware-erp/
├── backend/                    # Python FastAPI 后端
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py            # FastAPI 应用入口
│   │   ├── config.py          # 配置管理
│   │   ├── database.py        # SQLAlchemy 数据库连接
│   │   ├── models/            # 数据模型
│   │   ├── schemas/           # Pydantic 数据校验
│   │   ├── api/               # API 路由
│   │   ├── services/          # 业务逻辑层
│   │   └── utils/             # 工具函数
│   ├── alembic/               # 数据库迁移
│   ├── tests/                 # 测试用例
│   ├── requirements.txt
│   ├── Dockerfile
│   └── start.py
│
├── frontend/                  # Vue 3 前端
│   ├── src/
│   │   ├── components/
│   │   ├── views/
│   │   ├── api/
│   │   ├── store/
│   │   └── router/
│   ├── package.json
│   └── Dockerfile
│
├── docker-compose.yml
├── .env.example
└── README.md
```

### 3.3 Python 核心依赖

```txt
# requirements.txt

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

---

## 4. 界面设计

### 4.1 设计原则

1. **简洁直观**：每个页面只做一件事，减少学习成本
2. **紧凑高效**：一页完成操作，减少跳转和等待
3. **数据优先**：关键数据突出显示，减少视觉干扰
4. **容错友好**：自动保存、操作确认、错误提示

### 4.2 核心页面

#### 送货单录入页
- **布局**: 紧凑布局（单页完成）
- **元素**: 客户选择、日期、单号、商品明细表格、备注、合计金额、保存按钮
- **交互**: 客户自动补全、历史商品提示、自动计算金额

#### 对账单生成页
- **布局**: 查询条件 + 统计卡片 + 明细表格
- **元素**: 客户选择、日期范围、查询按钮、统计卡片、明细表格（支持多选）、导出按钮
- **交互**: 筛选查询、多选记录、导出Excel对账单

#### 往来账管理页
- **布局**: 统计卡片 + 查询栏 + 客户欠款表格
- **元素**: 客户总数、欠款客户数、应收总额、本月已收、搜索框、欠款筛选、客户欠款表格
- **交互**: 欠款优先排序、搜索筛选、查看明细、一键对账

---

## 5. 数据库设计

### 5.1 ER 图

```
┌─────────────┐       ┌──────────────────┐       ┌─────────────┐
│  Customer   │       │  DeliveryOrder   │       │    User     │
├─────────────┤       ├──────────────────┤       ├─────────────┤
│ id (PK)     │◄──────┤ id (PK)          │       │ id (PK)     │
│ name        │       │ order_no         │       │ username    │
│ contact     │       │ customer_id (FK) │       │ password    │
│ phone       │       │ order_date       │       │ role        │
│ address     │       │ total_amount     │       │ created_at  │
│ created_at  │       │ remark           │       └─────────────┘
└─────────────┘       │ status           │
                      │ created_by (FK)  │
                      │ created_at       │
                      └──────────────────┘
                               │
                               ▼
                      ┌──────────────────┐
                      │DeliveryOrderItem │
                      ├──────────────────┤
                      │ id (PK)          │
                      │ order_id (FK)    │
                      │ product_name     │
                      │ spec             │
                      │ unit             │
                      │ quantity         │
                      │ price            │
                      │ amount           │
                      └──────────────────┘
```

### 5.2 核心表结构

详见第2.3节数据模型设计。

---

## 6. API 设计

### 6.1 RESTful API 规范

- 使用 RESTful 风格
- 资源名称使用复数形式
- HTTP 方法表示操作类型
- 响应格式统一

### 6.2 核心接口列表

详见第2.4节 API 接口设计。

---

## 7. 部署方案

### 7.1 SaaS 部署

- 使用 Docker Compose 编排
- PostgreSQL 作为数据库
- Nginx 反向代理 + SSL
- 自动化备份策略

### 7.2 本地部署

- Docker 一键部署
- SQLite 作为数据库（零配置）
- 数据自动备份到本地目录
- 支持离线使用

---

## 8. 开发计划

### 8.1 里程碑

| 阶段 | 时间 | 目标 |
|------|------|------|
| **M1: 基础架构** | Week 1-2 | 项目搭建、数据库设计、基础接口 |
| **M2: 核心功能** | Week 3-4 | 送货单录入、对账单生成、往来账管理 |
| **M3: 完善优化** | Week 5-6 | Excel导出、界面优化、性能优化 |
| **M4: 部署上线** | Week 7-8 | 测试、文档、部署、上线 |

### 8.2 任务分解

详见后续《实现计划》文档。

---

## 9. 风险评估

| 风险 | 影响 | 应对措施 |
|------|------|----------|
| Excel格式兼容性问题 | 高 | 使用OpenPyXL标准库，充分测试 |
| 大数据量性能问题 | 中 | 数据库索引优化、分页查询 |
| 用户接受度低 | 中 | 简洁设计、充分测试、提供培训 |
| 数据安全问题 | 高 | 数据加密、备份策略、权限控制 |

---

## 10. 附录

### 10.1 术语表

| 术语 | 说明 |
|------|------|
| 送货单 | 记录向客户送货的凭证，包含商品明细、数量、金额 |
| 对账单 | 按月汇总向客户发送的应收款项清单 |
| 往来账 | 记录与客户之间的应收应付账务 |
| 期初欠款 | 上月末的欠款余额 |
| 期末欠款 | 本月末的欠款余额 |

### 10.2 参考文档

- FastAPI 官方文档: https://fastapi.tiangolo.com/
- SQLAlchemy 2.0 文档: https://docs.sqlalchemy.org/
- Pandas 文档: https://pandas.pydata.org/docs/
- Vue 3 文档: https://vuejs.org/

---

**文档版本历史**

| 版本 | 日期 | 修改内容 | 作者 |
|------|------|----------|------|
| V1.0 | 2025-04-12 | 初始版本 | Claude |

---

**审核确认**

- [ ] 产品负责人审核
- [ ] 技术负责人审核
- [ ] 设计确认

**确认签字**: _______________
