"""
五金进销存管理系统 - FastAPI 后端应用
Hardware Inventory Management System - FastAPI Backend Application

此包包含五金进销存系统的后端实现，使用 FastAPI 和 SQLAlchemy 2.0 构建。
"""

__version__ = "0.1.0"
__author__ = "Hardware Industry Team"

# 导出主要组件
from app.config import Settings, get_settings
from app.database import Base, get_db, init_db

__all__ = [
    "Settings",
    "get_settings",
    "Base",
    "get_db",
    "init_db",
]
