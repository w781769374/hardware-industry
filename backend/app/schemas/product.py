# -*- coding: utf-8 -*-
"""
产品 Schema 模块
"""

from datetime import datetime
from decimal import Decimal
from typing import List, Optional

from pydantic import Field

from .base import (
    BaseCreateSchema,
    BaseResponseSchema,
    BaseSchema,
    BaseUpdateSchema,
    PaginatedResponse,
)


class ProductBase(BaseSchema):
    """产品基础 Schema"""

    name: str = Field(..., min_length=1, max_length=200, description="产品名称")
    product_code: Optional[str] = Field(None, max_length=50, description="产品编号")
    code: Optional[str] = Field(None, max_length=50, description="产品编码")
    specification: Optional[str] = Field(None, max_length=200, description="规格型号")
    unit: str = Field(default="件", max_length=20, description="单位")
    category: Optional[str] = Field(None, max_length=50, description="分类")
    brand: Optional[str] = Field(None, max_length=50, description="品牌")
    barcode: Optional[str] = Field(None, max_length=50, description="条形码")
    description: Optional[str] = Field(None, max_length=500, description="描述")
    purchase_price: Optional[Decimal] = Field(None, ge=0, description="采购价")
    selling_price: Optional[Decimal] = Field(None, ge=0, description="销售价")
    default_supplier_id: Optional[int] = Field(None, description="默认供应商ID")
    customer_id: Optional[int] = Field(None, description="客户ID")
    unit_price: Optional[Decimal] = Field(None, ge=0, description="兼容前端单价")
    cost_price: Optional[Decimal] = Field(None, ge=0, description="兼容前端成本价")
    remarks: Optional[str] = Field(None, max_length=500, description="兼容前端备注")
    is_active: bool = Field(default=True, description="是否启用")


class ProductCreate(ProductBase, BaseCreateSchema):
    """创建产品 Schema"""

    pass


class ProductUpdate(BaseUpdateSchema):
    """更新产品 Schema"""

    name: Optional[str] = Field(None, min_length=1, max_length=200)
    product_code: Optional[str] = Field(None, max_length=50)
    code: Optional[str] = Field(None, max_length=50)
    specification: Optional[str] = Field(None, max_length=200)
    unit: Optional[str] = Field(None, max_length=20)
    category: Optional[str] = Field(None, max_length=50)
    brand: Optional[str] = Field(None, max_length=50)
    barcode: Optional[str] = Field(None, max_length=50)
    description: Optional[str] = Field(None, max_length=500)
    purchase_price: Optional[Decimal] = Field(None, ge=0)
    selling_price: Optional[Decimal] = Field(None, ge=0)
    default_supplier_id: Optional[int] = None
    customer_id: Optional[int] = None
    unit_price: Optional[Decimal] = Field(None, ge=0)
    cost_price: Optional[Decimal] = Field(None, ge=0)
    remarks: Optional[str] = Field(None, max_length=500)
    is_active: Optional[bool] = None


class ProductInDB(ProductBase):
    """数据库中的产品 Schema"""

    id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ProductResponse(ProductInDB, BaseResponseSchema):
    """产品响应 Schema"""

    pass


class ProductSummary(BaseSchema):
    """产品摘要信息"""

    id: int
    name: str
    product_code: Optional[str] = None
    code: Optional[str] = None
    specification: Optional[str] = None
    unit: str
    customer_id: Optional[int] = None


class ProductListResponse(PaginatedResponse):
    """产品列表响应"""

    data: List[ProductResponse]


class ProductSearchParams(BaseSchema):
    """产品搜索参数"""

    keyword: Optional[str] = None
    category: Optional[str] = None
    brand: Optional[str] = None
    is_active: Optional[bool] = None


class ProductInventoryInfo(ProductResponse):
    """产品库存信息"""

    current_stock: Decimal = Field(default=0, description="当前库存")
    min_stock: Optional[Decimal] = Field(None, description="最低库存")
    max_stock: Optional[Decimal] = Field(None, description="最高库存")
    stock_status: str = Field(default="normal", description="库存状态")
