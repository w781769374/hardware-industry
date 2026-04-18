"""
FastAPI 应用入口
五金进销存管理系统后端 API 服务
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import api_router
from app.config import get_settings
from app.database import db_manager, init_db

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理

    在应用启动时执行初始化操作，在关闭时执行清理操作。

    启动时：
    1. 初始化数据库连接
    2. 创建数据库表（如果不存在）
    3. 记录启动日志

    关闭时：
    1. 关闭数据库连接
    2. 记录关闭日志
    """
    # 启动时的操作
    settings = get_settings()
    logger.info(f"Starting {settings.app_name} v{settings.app_version}")
    logger.info(f"Environment: {settings.environment}")
    logger.info(f"Debug mode: {settings.debug}")

    try:
        # 初始化数据库
        logger.info("Initializing database...")
        await init_db()
        logger.info("Database initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")
        raise

    yield  # 应用运行期间

    # 关闭时的操作
    logger.info("Shutting down application...")
    try:
        await db_manager.close()
        logger.info("Database connection closed")
    except Exception as e:
        logger.error(f"Error during shutdown: {e}")

    logger.info(f"{settings.app_name} stopped")


def create_application() -> FastAPI:
    """创建 FastAPI 应用实例

    配置应用的所有组件，包括中间件、路由、异常处理等。

    Returns:
        FastAPI: 配置完成的应用实例
    """
    settings = get_settings()

    # 创建 FastAPI 实例
    app = FastAPI(
        title=settings.app_name,
        description="""
        五金进销存管理系统 API

        提供商品管理、库存管理、销售管理、采购管理等功能的 RESTful API。

        ## 功能模块

        - **商品管理**: 商品分类、商品信息、价格管理
        - **库存管理**: 入库、出库、库存盘点、库存预警
        - **销售管理**: 销售订单、销售出库、客户管理
        - **采购管理**: 采购订单、采购入库、供应商管理
        - **财务管理**: 应收应付、收支明细、利润统计
        - **报表统计**: 销售报表、库存报表、财务报表
        """,
        version=settings.app_version,
        docs_url="/docs" if (settings.debug or settings.is_development()) else None,
        redoc_url="/redoc" if (settings.debug or settings.is_development()) else None,
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    # 配置 CORS 中间件
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=settings.cors_allow_credentials,
        allow_methods=settings.cors_allow_methods,
        allow_headers=settings.cors_allow_headers,
    )

    app.include_router(api_router, prefix="/api")

    # 注册根路由
    @app.get("/", tags=["Health"])
    async def root():
        """根路径 - 健康检查"""
        return {
            "status": "ok",
            "message": f"{settings.app_name} 运行正常",
            "version": settings.app_version,
            "environment": settings.environment,
        }

    # 健康检查端点
    @app.get("/health", tags=["Health"])
    async def health_check():
        """健康检查端点 - 用于监控和负载均衡"""
        return {
            "status": "healthy",
            "service": settings.app_name,
            "version": settings.app_version,
            "timestamp": None,  # TODO: 添加时间戳
        }

    # 就绪检查端点
    @app.get("/ready", tags=["Health"])
    async def readiness_check():
        """就绪检查端点 - 检查服务是否准备好接收流量"""
        # TODO: 添加数据库连接检查
        return {
            "status": "ready",
            "checks": {
                "database": "ok",  # TODO: 实际检查数据库连接
            },
        }

    # 配置错误处理器
    @app.exception_handler(Exception)
    async def general_exception_handler(request, exc):
        """通用异常处理器"""
        logger.error(f"Unhandled exception: {exc}", exc_info=True)
        return JSONResponse(
            status_code=500,
            content={
                "error": "Internal Server Error",
                "message": "服务器内部错误" if settings.is_production() else str(exc),
            },
        )

    return app


# 创建应用实例
app = create_application()
