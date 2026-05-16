# -*- coding: utf-8 -*-
"""
供应商 Schema 模块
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


class SupplierBase(BaseSchema):
    """供应商基础 Schema"""

    name: str = Field(..., min_length=1, max_length=100, description="供应商名称")
    code: Optional[str] = Field(None, max_length=50, description="供应商编码")
    contact: Optional[str] = Field(None, max_length=50, description="兼容前端联系人")
    contact_person: Optional[str] = Field(None, max_length=50, description="联系人")
    phone: Optional[str] = Field(None, max_length=20, description="联系电话")
    mobile: Optional[str] = Field(None, max_length=20, description="手机")
    fax: Optional[str] = Field(None, max_length=20, description="传真")
    email: Optional[str] = Field(None, max_length=100, description="邮箱")
    address: Optional[str] = Field(None, max_length=200, description="地址")
    province: Optional[str] = Field(None, max_length=50, description="省份")
    city: Optional[str] = Field(None, max_length=50, description="城市")
    district: Optional[str] = Field(None, max_length=50, description="区县")
    website: Optional[str] = Field(None, max_length=100, description="网站")
    tax_number: Optional[str] = Field(None, max_length=50, description="税号")
    tax_id: Optional[str] = Field(None, max_length=50, description="兼容前端税号")
    bank_name: Optional[str] = Field(None, max_length=100, description="开户行")
    bank_account: Optional[str] = Field(None, max_length=50, description="银行账号")
    bank_info: Optional[str] = Field(
        None, max_length=200, description="兼容前端银行信息"
    )
    payment_terms: Optional[str] = Field(None, max_length=100, description="付款条件")
    credit_limit: Optional[Decimal] = Field(None, ge=0, description="信用额度")
    settlement_mode: Optional[str] = Field(None, max_length=50, description="结算方式")
    category: Optional[str] = Field(None, max_length=50, description="供应商分类")
    level: Optional[str] = Field(None, max_length=20, description="供应商等级")
    main_products: Optional[str] = Field(None, max_length=500, description="主营产品")
    remark: Optional[str] = Field(None, max_length=500, description="备注")
    remarks: Optional[str] = Field(None, max_length=500, description="兼容前端备注")
    is_active: bool = Field(default=True, description="是否启用")

    @field_validator("phone", "mobile")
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


class SupplierCreate(SupplierBase, BaseCreateSchema):
    """创建供应商 Schema"""

    pass


class SupplierUpdate(BaseUpdateSchema):
    """更新供应商 Schema"""

    name: Optional[str] = Field(None, min_length=1, max_length=100)
    code: Optional[str] = Field(None, max_length=50)
    contact: Optional[str] = Field(None, max_length=50)
    contact_person: Optional[str] = Field(None, max_length=50)
    phone: Optional[str] = Field(None, max_length=20)
    mobile: Optional[str] = Field(None, max_length=20)
    fax: Optional[str] = Field(None, max_length=20)
    email: Optional[str] = Field(None, max_length=100)
    address: Optional[str] = Field(None, max_length=200)
    province: Optional[str] = Field(None, max_length=50)
    city: Optional[str] = Field(None, max_length=50)
    district: Optional[str] = Field(None, max_length=50)
    website: Optional[str] = Field(None, max_length=100)
    tax_number: Optional[str] = Field(None, max_length=50)
    tax_id: Optional[str] = Field(None, max_length=50)
    bank_name: Optional[str] = Field(None, max_length=100)
    bank_account: Optional[str] = Field(None, max_length=50)
    bank_info: Optional[str] = Field(None, max_length=200)
    payment_terms: Optional[str] = Field(None, max_length=100)
    credit_limit: Optional[Decimal] = Field(None, ge=0)
    settlement_mode: Optional[str] = Field(None, max_length=50)
    category: Optional[str] = Field(None, max_length=50)
    level: Optional[str] = Field(None, max_length=20)
    main_products: Optional[str] = Field(None, max_length=500)
    remark: Optional[str] = Field(None, max_length=500)
    remarks: Optional[str] = Field(None, max_length=500)
    is_active: Optional[bool] = None


class SupplierInDB(SupplierBase):
    """数据库中的供应商 Schema"""

    id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class SupplierResponse(SupplierInDB, BaseResponseSchema):
    """供应商响应 Schema"""

    pass


class SupplierSummary(BaseSchema):
    """供应商摘要信息"""

    id: int
    name: str
    code: Optional[str] = None
    contact_person: Optional[str] = None
    phone: Optional[str] = None


class SupplierListResponse(PaginatedResponse):
    """供应商列表响应"""

    data: List[SupplierResponse]


class SupplierSearchParams(BaseSchema):
    """供应商搜索参数"""

    keyword: Optional[str] = None
    category: Optional[str] = None
    level: Optional[str] = None
    is_active: Optional[bool] = None


class SupplierSimpleResponse(BaseSchema):
    """简化供应商响应（用于下拉选择）"""

    id: int
    name: str
    code: Optional[str] = None
