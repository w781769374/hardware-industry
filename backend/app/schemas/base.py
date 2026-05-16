# -*- coding: utf-8 -*-
"""
基础 Schema 模块
包含所有 Schema 的基类
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


class BaseSchema(BaseModel):
    """基础 Schema"""

    model_config = ConfigDict(from_attributes=True)


class TimestampMixin(BaseModel):
    """时间戳混入类"""

    created_at: datetime
    updated_at: datetime


class BaseCreateSchema(BaseSchema):
    """创建操作的基础 Schema"""

    pass


class BaseUpdateSchema(BaseSchema):
    """更新操作的基础 Schema"""

    pass


class BaseInDBSchema(BaseSchema, TimestampMixin):
    """数据库记录的基础 Schema"""

    id: int


class BaseResponseSchema(BaseInDBSchema):
    """响应数据的基础 Schema"""

    pass


class PaginationParams(BaseSchema):
    """分页参数"""

    page: int = 1
    page_size: int = 20


class PaginatedResponse(BaseSchema):
    """分页响应"""

    total: int
    page: int
    page_size: int
    pages: int


class DeleteResponse(BaseSchema):
    """删除响应"""

    message: str
    deleted_id: int
