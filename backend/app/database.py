"""
数据库连接模块
使用 SQLAlchemy 2.0 异步 API 进行数据库操作。
"""

from typing import AsyncGenerator

from sqlalchemy import Boolean, DateTime, Integer, Numeric, String, inspect, text
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import (
    AsyncConnection,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.config import get_settings
from app.models.base import Base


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


def _sqlite_default_for_column(column) -> str:
    if column.server_default is not None:
        return f" DEFAULT {column.server_default.arg}"

    if column.default is not None and column.default.is_scalar:
        value = column.default.arg
        if isinstance(value, bool):
            return f" DEFAULT {1 if value else 0}"
        if isinstance(value, (int, float)):
            return f" DEFAULT {value}"
        if isinstance(value, str):
            return f" DEFAULT '{value}'"

    if isinstance(column.type, (Integer, Numeric, Boolean)):
        return " DEFAULT 0"
    if isinstance(column.type, String):
        return " DEFAULT ''"
    if isinstance(column.type, DateTime):
        return " DEFAULT CURRENT_TIMESTAMP"
    return " DEFAULT ''"


def _sync_sqlite_schema(sync_conn: Connection, metadata) -> None:
    inspector = inspect(sync_conn)
    existing_tables = set(inspector.get_table_names())

    for table in metadata.sorted_tables:
        if table.name not in existing_tables:
            continue

        existing_columns = {
            column["name"] for column in inspector.get_columns(table.name)
        }
        for column in table.columns:
            if column.name in existing_columns:
                continue

            column_type = column.type.compile(dialect=sync_conn.dialect)
            nullable = "" if column.nullable else " NOT NULL"
            default = "" if column.nullable else _sqlite_default_for_column(column)
            sync_conn.execute(
                text(
                    f'ALTER TABLE "{table.name}" ADD COLUMN "{column.name}" {column_type}{nullable}{default}'
                )
            )

    if "statements" in existing_tables:
        statement_columns = {
            column["name"] for column in inspector.get_columns("statements")
        }
        if {"year", "month", "period_start"}.issubset(statement_columns):
            sync_conn.execute(text("""
                    UPDATE statements
                    SET
                        year = CAST(strftime('%Y', period_start) AS INTEGER),
                        month = CAST(strftime('%m', period_start) AS INTEGER)
                    WHERE (year IS NULL OR year = 0 OR month IS NULL OR month = 0)
                        AND period_start IS NOT NULL
                    """))


async def ensure_sqlite_schema(conn: AsyncConnection, metadata) -> None:
    """Add columns introduced after an existing local SQLite DB was created."""
    if conn.dialect.name != "sqlite":
        return
    await conn.run_sync(_sync_sqlite_schema, metadata)


async def init_db() -> None:
    """初始化数据库

    创建所有定义的表结构。
    通常在应用首次启动时调用。
    """
    db_manager.initialize()
    async with db_manager.engine.begin() as conn:
        # 创建所有表
        await conn.run_sync(Base.metadata.create_all)
        await ensure_sqlite_schema(conn, Base.metadata)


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
