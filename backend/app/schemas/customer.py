# -*- coding: utf-8 -*-
"""
客户 Schema 模块
"""

from datetime import datetime
from decimal import Decimal
from typing import List, Optional

from pydantic import Field, field_validator

from .base import (
    BaseCreateSchema,
    BaseResponseSchema,
    BaseSchema,
    BaseUpdateSchema,
    PaginatedResponse,
)


class CustomerBase(BaseSchema):
    """客户基础 Schema"""

    name: str = Field(..., min_length=1, max_length=100, description="客户名称")
    code: Optional[str] = Field(None, max_length=50, description="客户编码")
    contact_person: Optional[str] = Field(None, max_length=50, description="联系人")
    phone: Optional[str] = Field(None, max_length=20, description="联系电话")
    address: Optional[str] = Field(None, max_length=200, description="地址")
    email: Optional[str] = Field(None, max_length=100, description="邮箱")
    tax_number: Optional[str] = Field(None, max_length=50, description="税号")
    bank_name: Optional[str] = Field(None, max_length=100, description="开户行")
    bank_account: Optional[str] = Field(None, max_length=50, description="银行账号")
    credit_limit: Optional[Decimal] = Field(None, ge=0, description="信用额度")
    payment_terms: Optional[str] = Field(None, max_length=100, description="付款条件")
    remark: Optional[str] = Field(None, max_length=500, description="备注")
    is_active: bool = Field(default=True, description="是否启用")

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, v):
        if v and not v.replace("-", "").replace(" ", "").isdigit():
            raise ValueError("电话号码格式不正确")
        return v

    @field_validator("email")
    @classmethod
    def validate_email(cls, v):
        if v and "@" not in v:
            raise ValueError("邮箱格式不正确")
        return v


class CustomerCreate(CustomerBase, BaseCreateSchema):
    """创建客户 Schema"""

    pass


class CustomerUpdate(BaseUpdateSchema):
    """更新客户 Schema"""

    name: Optional[str] = Field(None, min_length=1, max_length=100)
    code: Optional[str] = Field(None, max_length=50)
    contact_person: Optional[str] = Field(None, max_length=50)
    phone: Optional[str] = Field(None, max_length=20)
    address: Optional[str] = Field(None, max_length=200)
    email: Optional[str] = Field(None, max_length=100)
    tax_number: Optional[str] = Field(None, max_length=50)
    bank_name: Optional[str] = Field(None, max_length=100)
    bank_account: Optional[str] = Field(None, max_length=50)
    credit_limit: Optional[Decimal] = Field(None, ge=0)
    payment_terms: Optional[str] = Field(None, max_length=100)
    remark: Optional[str] = Field(None, max_length=500)
    is_active: Optional[bool] = None


class CustomerInDB(CustomerBase):
    """数据库中的客户 Schema"""

    id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class CustomerResponse(CustomerInDB, BaseResponseSchema):
    """客户响应 Schema"""

    pass


class CustomerSimpleResponse(BaseSchema):
    """客户简要信息（用于下拉选择等场景）"""

    id: int
    name: str
    code: Optional[str] = None


class CustomerSummary(BaseSchema):
    """客户摘要信息"""

    id: int
    name: str
    code: Optional[str] = None
    contact_person: Optional[str] = None
    phone: Optional[str] = None


class CustomerListResponse(PaginatedResponse):
    """客户列表响应"""

    data: List[CustomerResponse]


class CustomerSearchParams(BaseSchema):
    """客户搜索参数"""

    keyword: Optional[str] = None
    is_active: Optional[bool] = None
    has_credit_limit: Optional[bool] = None
