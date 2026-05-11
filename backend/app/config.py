"""
配置管理模块
使用 Pydantic Settings 管理应用配置，支持从环境变量和 .env 文件加载配置。
"""

from functools import lru_cache
from typing import Literal, Optional
from pydantic import Field, PostgresDsn, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """应用配置类

    所有配置项都可以通过环境变量覆盖，优先级：
    1. 环境变量
    2. .env 文件
    3. 默认值
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",  # 忽略未定义的环境变量
    )

    # 应用基础配置
    app_name: str = Field(default="五金进销存管理系统", description="应用名称")
    app_version: str = Field(default="0.1.0", description="应用版本")
    debug: bool = Field(default=False, description="调试模式")
    environment: Literal["development", "testing", "production"] = Field(
        default="development", description="运行环境"
    )

    # 服务器配置
    host: str = Field(default="0.0.0.0", description="服务器监听地址")
    port: int = Field(default=8000, description="服务器端口")
    reload: bool = Field(default=False, description="自动重载（仅开发环境）")

    # 数据库配置
    database_url: Optional[str] = Field(
        default=None, description="数据库连接字符串（优先使用）"
    )
    db_driver: Literal["postgresql+asyncpg", "sqlite+aiosqlite"] = Field(
        default="sqlite+aiosqlite", description="数据库驱动"
    )
    db_host: str = Field(default="localhost", description="数据库主机")
    db_port: int = Field(default=5432, description="数据库端口")
    db_name: str = Field(default="hardware_inventory", description="数据库名称")
    db_user: str = Field(default="postgres", description="数据库用户")
    db_password: str = Field(default="", description="数据库密码")

    # SQLite 特定配置
    sqlite_db_path: str = Field(
        default="./hardware_inventory.db", description="SQLite 数据库文件路径"
    )

    # 安全配置
    secret_key: str = Field(
        default="your-secret-key-change-this-in-production",
        description="应用密钥（用于 JWT 签名等）",
    )
    access_token_expire_minutes: int = Field(
        default=60 * 24, description="访问令牌过期时间（分钟）"
    )

    # CORS 配置
    cors_origins: list[str] = Field(
        default=[
            "http://localhost:3000",
            "http://127.0.0.1:3000",
            "http://localhost:5173",
            "http://localhost:5174",
            "http://localhost:5175",
            "http://localhost:5176",
            "http://localhost:5177",
            "http://localhost:5178",
            "http://localhost:5179",
            "http://127.0.0.1:5173",
            "http://127.0.0.1:5174",
            "http://127.0.0.1:5175",
            "http://127.0.0.1:5176",
            "http://127.0.0.1:5177",
            "http://127.0.0.1:5178",
            "http://127.0.0.1:5179",
        ],
        description="允许的 CORS 来源",
    )
    cors_allow_credentials: bool = Field(default=True, description="允许携带凭证")
    cors_allow_methods: list[str] = Field(
        default=["*"], description="允许的 HTTP 方法"
    )
    cors_allow_headers: list[str] = Field(
        default=["*"], description="允许的 HTTP 头"
    )

    # 日志配置
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = Field(
        default="INFO", description="日志级别"
    )
    log_format: str = Field(
        default="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        description="日志格式",
    )

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, v):
        """解析 CORS 来源，支持字符串或列表"""
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",")]
        return v

    @field_validator("secret_key")
    @classmethod
    def validate_secret_key(cls, v: str, info) -> str:
        """验证密钥安全性"""
        if len(v) < 32 and info.data.get("environment") == "production":
            raise ValueError("密钥长度必须至少 32 位（生产环境）")
        return v

    def get_database_url(self) -> str:
        """获取数据库连接字符串

        优先级：
        1. 直接配置的 database_url
        2. 根据 db_driver 和组件配置构建
        """
        if self.database_url:
            return self.database_url

        if self.db_driver == "sqlite+aiosqlite":
            return f"{self.db_driver}:///{self.sqlite_db_path}"

        return (
            f"{self.db_driver}://{self.db_user}:{self.db_password}"
            f"@{self.db_host}:{self.db_port}/{self.db_name}"
        )

    def is_development(self) -> bool:
        """是否为开发环境"""
        return self.environment == "development"

    def is_production(self) -> bool:
        """是否为生产环境"""
        return self.environment == "production"

    def is_testing(self) -> bool:
        """是否为测试环境"""
        return self.environment == "testing"


@lru_cache
def get_settings() -> Settings:
    """获取应用配置（缓存以提高性能）

    使用 lru_cache 确保配置只被创建一次，提高性能。
    """
    return Settings()
