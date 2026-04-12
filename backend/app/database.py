"""
数据库连接模块
使用 SQLAlchemy 2.0 异步 API 进行数据库操作。
"""

from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import declarative_base

from app.config import get_settings

# 创建声明性基类
# 所有模型类都将继承此类
Base = declarative_base()


class DatabaseManager:
    """数据库管理器

    封装数据库引擎和会话管理功能。
    使用单例模式确保全局只有一个引擎实例。
    """

    _instance = None
    _engine = None
    _async_session_maker = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def initialize(self) -> None:
        """初始化数据库引擎和会话工厂

        根据配置创建异步引擎和会话工厂。
        此方法应在应用启动时调用一次。
        """
        settings = get_settings()
        database_url = settings.get_database_url()

        # 创建异步引擎
        # echo=True 仅在调试模式下启用 SQL 日志
        # pool_pre_ping=True 确保连接有效性
        self._engine = create_async_engine(
            database_url,
            echo=settings.debug and settings.log_level == "DEBUG",
            pool_pre_ping=True,
            pool_recycle=3600,  # 连接回收时间（秒）
        )

        # 创建异步会话工厂
        # autocommit=False: 需要显式提交
        # autoflush=False: 需要显式刷新
        # expire_on_commit=False: 提交后对象不失效
        self._async_session_maker = async_sessionmaker(
            self._engine,
            autocommit=False,
            autoflush=False,
            expire_on_commit=False,
            class_=AsyncSession,
        )

    @property
    def engine(self):
        """获取数据库引擎"""
        if self._engine is None:
            raise RuntimeError("Database not initialized. Call initialize() first.")
        return self._engine

    @property
    def session_maker(self):
        """获取会话工厂"""
        if self._async_session_maker is None:
            raise RuntimeError("Database not initialized. Call initialize() first.")
        return self._async_session_maker

    async def close(self) -> None:
        """关闭数据库连接

        在应用关闭时调用，释放所有连接资源。
        """
        if self._engine is not None:
            await self._engine.dispose()
            self._engine = None
            self._async_session_maker = None


# 全局数据库管理器实例
db_manager = DatabaseManager()


async def init_db() -> None:
    """初始化数据库

    创建所有定义的表结构。
    通常在应用首次启动时调用。
    """
    db_manager.initialize()
    async with db_manager.engine.begin() as conn:
        # 创建所有表
        await conn.run_sync(Base.metadata.create_all)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """获取数据库会话（依赖注入用）

    用于 FastAPI 的依赖注入系统，确保每个请求都有独立的会话，
    并在请求结束时正确关闭会话。

    Yields:
        AsyncSession: 异步数据库会话

    Example:
        @app.get("/items")
        async def get_items(db: AsyncSession = Depends(get_db)):
            ...
    """
    if db_manager.session_maker is None:
        raise RuntimeError("Database not initialized. Call init_db() first.")

    async with db_manager.session_maker() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
