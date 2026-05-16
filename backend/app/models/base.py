# -*- coding: utf-8 -*-
"""
基础模型模块
提供所有数据库模型的基类
"""

from datetime import datetime

from sqlalchemy import Column, DateTime, Integer, event
from sqlalchemy.orm import declarative_base

# 创建基础类
Base = declarative_base()


class BaseModel(Base):
    """基础模型类

    所有数据库模型都应该继承此类
    提供通用的 id, created_at, updated_at 字段
    """

    __abstract__ = True  # 抽象基类，不创建实际表

    # 主键
    id = Column(Integer, primary_key=True, autoincrement=True, comment="主键ID")

    # 时间戳
    created_at = Column(
        DateTime, nullable=False, default=datetime.utcnow, comment="创建时间"
    )
    updated_at = Column(
        DateTime,
        nullable=False,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        comment="更新时间",
    )

    def __repr__(self):
        return f"<{self.__class__.__name__}(id={self.id})>"

    def to_dict(self):
        """将模型转换为字典"""
        return {
            "id": self.id,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


# 监听 before_update 事件，自动更新 updated_at
@event.listens_for(BaseModel, "before_update", propagate=True)
def update_timestamp(mapper, connection, target):
    """在更新前自动设置 updated_at"""
    target.updated_at = datetime.utcnow()
