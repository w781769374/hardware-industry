# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## gstack Integration

This project uses [gstack](https://github.com/garrytan/gstack) for web browsing and development workflows.

### Available Skills

| Skill | Description |
|-------|-------------|
| `/browse` | **Web browsing** - Use this for all web browsing tasks |
| `/review` | Code review |
| `/ship` | Shipping checklist |
| `/canary` | Canary deployment |
| `/benchmark` | Performance benchmarking |
| `/qa` | QA testing |
| `/retro` | Retrospective |
| `/investigate` | Investigation |
| `/plan-eng-review` | Engineering review planning |
| `/design-review` | Design review |
| `/office-hours` | Schedule office hours |

### Web Browsing

**Important**: Use the `/browse` skill from gstack for all web browsing tasks. Do not use `mcp__claude-in-chrome__*` tools.

To use the browse skill:
```bash
/browse <url>
```

Example:
```bash
/browse https://example.com
```


## Project Overview

This is a **五金进销存管理系统** (Hardware Inventory Management System) - a lightweight ERP for the hardware industry focusing on:

- Customer & Supplier Management
- Product Catalog
- Inventory Management (with low stock warnings)
- Delivery Orders (workflow: draft → submitted → confirmed → cancelled)
- Statements/Reconciliation (workflow: draft → confirmed → sent → settled)
- Ledger/Accounts Receivable

## Technology Stack

- **Backend**: FastAPI + SQLAlchemy 2.0 + PostgreSQL (async)
- **Frontend**: (Reserved) Vue 3 / React in `frontend/src/`
- **Deployment**: Docker Compose with multi-stage builds
- **Migrations**: Alembic

## Development Commands

### Local Development (without Docker)

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run migrations (if needed)
alembic upgrade head

# Start development server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Run tests
pytest
```

### Docker Development

```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f backend

# Run migrations
docker-compose exec backend alembic upgrade head

# Stop all services
docker-compose down

# Rebuild after dependency changes
docker-compose up -d --build
```

### Testing

```bash
cd backend

# Run all tests
pytest

# Run with coverage
pytest --cov=app --cov-report=term-missing

# Run specific test file
pytest tests/test_customers.py

# Run a single test
pytest tests/test_customers.py::test_create_customer
```

## Code Architecture

### Directory Structure

```
backend/
├── alembic/              # Database migrations
│   ├── versions/         # Migration files
│   └── env.py           # Alembic configuration
├── app/
│   ├── api/             # API routes
│   │   ├── deps.py      # Dependencies (DB session, auth)
│   │   ├── customers.py
│   │   ├── products.py
│   │   ├── suppliers.py
│   │   ├── delivery_orders.py
│   │   ├── statements.py
│   │   ├── inventory.py
│   │   └── ledger.py
│   ├── models/          # SQLAlchemy models
│   │   ├── base.py      # Base model with common fields
│   │   └── models.py    # All entity models
│   ├── schemas/         # Pydantic schemas
│   │   ├── base.py      # Base schema classes
│   │   ├── customer.py
│   │   ├── product.py
│   │   ├── supplier.py
│   │   ├── delivery_order.py
│   │   ├── statement.py
│   │   ├── inventory.py
│   │   └── __init__.py
│   ├── services/        # Business logic (planned)
│   ├── utils/           # Utility functions
│   ├── config.py        # Pydantic Settings configuration
│   ├── database.py      # Database connection/session
│   └── main.py          # FastAPI application entry
├── tests/               # Test files (planned)
├── requirements.txt     # Python dependencies
├── Dockerfile          # Multi-stage Docker build
└── alembic.ini         # Alembic configuration
```

### Key Patterns

**SQLAlchemy 2.0 Style Models** (`app/models/models.py`):
- Uses `Mapped[]` and `mapped_column()` for type hints
- All models inherit from `BaseModel` in `app/models/base.py`
- Common fields (id, created_at, updated_at) in base model
- Relationships defined with type annotations

**Pydantic v2 Schemas** (`app/schemas/`):
- Base schema classes in `base.py`: `BaseSchema`, `BaseCreateSchema`, `BaseUpdateSchema`, `BaseResponseSchema`
- Separate schemas for Create, Update, and Response operations
- `ConfigDict(from_attributes=True)` for ORM mode
- Field validators for business rules

**API Routes** (`app/api/`):
- Dependency injection for DB sessions via `deps.get_db()`
- Standard CRUD patterns: `GET /`, `GET /{id}`, `POST /`, `PUT /{id}`, `DELETE /{id}`
- Pagination with `CommonQueryParams`
- Workflow endpoints for state transitions (submit, confirm, cancel)

**Database** (`app/database.py`):
- Async SQLAlchemy with `create_async_engine`
- `AsyncSessionLocal` for session creation
- Database manager singleton pattern

**Configuration** (`app/config.py`):
- Pydantic Settings with environment variable support
- `.env` file loading via `SettingsConfigDict`
- Environment-specific defaults

### Business Workflows

**Delivery Order Workflow**:
1. `draft` → `submitted` (POST /delivery-orders/{id}/submit)
2. `submitted` → `confirmed` (POST /delivery-orders/{id}/confirm)
3. Any state → `cancelled` (POST /delivery-orders/{id}/cancel)

**Statement Workflow**:
1. `draft` → `confirmed` (POST /statements/{id}/confirm)
2. `confirmed` → `sent` (POST /statements/{id}/send)
3. `sent` → `settled` (POST /statements/{id}/settle)

**Inventory Management**:
- Low stock warnings when `quantity < min_quantity`
- Stock movements tracked via delivery orders
- Inventory adjustments via dedicated endpoints

## Important Notes

1. **Async Database Operations**: All DB operations are async using SQLAlchemy 2.0's async support. Always use `await` with DB calls.

2. **Decimal Handling**: Monetary values use `Decimal` (SQLAlchemy `Numeric`). Pydantic schemas also use `Decimal` for precision.

3. **No Authentication Yet**: The `get_current_user()` dependency in `deps.py` returns a mock user. JWT authentication is planned but not implemented.

4. **Testing Infrastructure**: Pytest is configured but test files are not yet written (planned in Task 6).

5. **Frontend**: The `frontend/` directory exists but is empty (reserved for future Vue/React development).

6. **Migration Strategy**: Alembic is configured. Run `alembic revision --autogenerate -m "message"` to create migrations after model changes.

7. **Environment Variables**: Copy `.env.example` to `.env` and configure values for local development.

## gstack Configuration

This project uses **gstack** for web browsing and browser automation tasks.

### Web Browsing Guidelines

- **Use `/browse` skill** from gstack for all web browsing tasks
- **Do NOT use** `mcp__claude-in-chrome__*` tools

### Available gstack Skills

- `/office-hours` - Office hours management
- `/plan-ceo-review` - CEO review planning
- `/plan-eng-review` - Engineering review planning
- `/plan-design-review` - Design review planning
- `/design-consultation` - Design consultation
- `/design-shotgun` - Rapid design iteration
- `/design-html` - HTML design tasks
- `/review` - Code/design review
- `/ship` - Deployment and shipping
- `/land-and-deploy` - Landing and deployment
- `/canary` - Canary deployments
- `/benchmark` - Performance benchmarking
- `/browse` - **Web browsing (use this for all web tasks)**
- `/connect-chrome` - Chrome browser connection
- `/qa` - Quality assurance testing
- `/qa-only` - QA only mode
- `/design-review` - Design review process
- `/setup-browser-cookies` - Browser cookie setup
- `/setup-deploy` - Deployment setup
- `/retro` - Retrospectives
- `/investigate` - Investigation tasks
- `/document-release` - Release documentation
- `/codex` - Codex operations
- `/cso` - CSO operations
- `/autoplan` - Automated planning
- `/plan-devex-review` - DevEx review planning
- `/devex-review` - DevEx review
- `/careful` - Careful mode
- `/freeze` - Freeze operations
- `/guard` - Guard operations
- `/unfreeze` - Unfreeze operations
- `/gstack-upgrade` - gstack upgrade
- `/learn` - Learning mode

### Want to add gstack to the current project?

If you want teammates to also have access to gstack in this project, I can add the configuration to the repository.
