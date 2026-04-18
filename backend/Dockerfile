# =============================================================================
# 五金进销存管理系统 - FastAPI 后端 Dockerfile
# Hardware Inventory Management System - FastAPI Backend Dockerfile
# =============================================================================

# -----------------------------------------------------------------------------
# 第一阶段：构建阶段 (Builder Stage)
# 安装依赖并准备运行环境
# -----------------------------------------------------------------------------
FROM python:3.11-slim as builder

# 设置环境变量
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# 安装系统依赖
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libpq-dev \
    curl \
    && rm -rf /var/lib/apt/lists/*

# 设置工作目录
WORKDIR /build

# 先复制依赖文件（利用 Docker 缓存层）
COPY requirements.txt .

# 创建虚拟环境并安装依赖
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"
RUN pip install --upgrade pip && \
    pip install -r requirements.txt

# -----------------------------------------------------------------------------
# 第二阶段：开发阶段 (Development Stage)
# 包含开发工具和调试功能
# -----------------------------------------------------------------------------
FROM python:3.11-slim as development

# 设置环境变量
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    APP_HOME=/app \
    PATH="/opt/venv/bin:$PATH"

# 安装运行时系统依赖和开发工具
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 \
    curl \
    vim \
    htop \
    net-tools \
    iputils-ping \
    && rm -rf /var/lib/apt/lists/* \
    && apt-get clean

# 从构建阶段复制虚拟环境
COPY --from=builder /opt/venv /opt/venv

# 创建应用目录
WORKDIR $APP_HOME

# 创建非 root 用户运行应用（安全最佳实践）
RUN groupadd -r appgroup && useradd -r -g appgroup appuser && \
    chown -R appuser:appgroup $APP_HOME

# 复制应用代码
COPY --chown=appuser:appgroup ./app ./app

# 创建日志目录
RUN mkdir -p $APP_HOME/logs && chown -R appuser:appgroup $APP_HOME/logs

# 切换到非 root 用户
USER appuser

# 暴露端口
EXPOSE 8000

# 健康检查
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# 开发环境启动命令（带热重载）
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]

# -----------------------------------------------------------------------------
# 第三阶段：生产阶段 (Production Stage)
# 仅包含运行应用所需的最小内容，优化性能和安全
# -----------------------------------------------------------------------------
FROM python:3.11-slim as production

# 设置环境变量
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    APP_HOME=/app \
    PATH="/opt/venv/bin:$PATH"

# 安装运行时系统依赖（最小化）
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 \
    curl \
    && rm -rf /var/lib/apt/lists/* \
    && apt-get clean

# 从构建阶段复制虚拟环境
COPY --from=builder /opt/venv /opt/venv

# 创建应用目录
WORKDIR $APP_HOME

# 创建非 root 用户运行应用（安全最佳实践）
RUN groupadd -r appgroup && useradd -r -g appgroup appuser && \
    chown -R appuser:appgroup $APP_HOME

# 复制应用代码
COPY --chown=appuser:appgroup ./app ./app

# 创建日志和媒体目录
RUN mkdir -p $APP_HOME/logs $APP_HOME/media && \
    chown -R appuser:appgroup $APP_HOME/logs $APP_HOME/media

# 切换到非 root 用户
USER appuser

# 暴露端口
EXPOSE 8000

# 健康检查
HEALTHCHECK --interval=30s --timeout=10s --start-period=30s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# 生产环境启动命令（使用 gunicorn + uvicorn workers）
# 优化配置：
# --workers: worker 进程数，建议设置为 CPU 核心数 * 2 + 1
# --worker-class: 使用 uvicorn.workers.UvicornWorker 支持 ASGI
# --bind: 绑定地址和端口
# --timeout: 超时时间（秒）
# --keep-alive: keep-alive 连接持续时间（秒）
# --max-requests: worker 处理的最大请求数，防止内存泄漏
# --max-requests-jitter: 最大请求数的随机偏移，避免同时重启所有 worker
# --preload: 预加载应用，减少内存使用
# --access-logfile: 访问日志文件
# --error-logfile: 错误日志文件
# --log-level: 日志级别
CMD ["gunicorn", "app.main:app", \
     "--workers", "4", \
     "--worker-class", "uvicorn.workers.UvicornWorker", \
     "--bind", "0.0.0.0:8000", \
     "--timeout", "120", \
     "--keep-alive", "5", \
     "--max-requests", "1000", \
     "--max-requests-jitter", "100", \
     "--preload", \
     "--access-logfile", "-", \
     "--error-logfile", "-", \
     "--log-level", "info"]