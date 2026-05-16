# -*- coding: utf-8 -*-
"""
库存 Schema 模块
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


class InventoryBase(BaseSchema):
    """库存基础 Schema"""

    product_id: int = Field(..., description="产品ID")
    warehouse_id: Optional[int] = Field(None, description="仓库ID")
    current_quantity: Decimal = Field(default=0, ge=0, description="当前库存数量")
    available_quantity: Decimal = Field(default=0, description="可用数量")
    reserved_quantity: Decimal = Field(default=0, ge=0, description="预留数量")
    min_stock: Optional[Decimal] = Field(None, ge=0, description="最低库存")
    max_stock: Optional[Decimal] = Field(None, ge=0, description="最高库存")
    safety_stock: Optional[Decimal] = Field(None, ge=0, description="安全库存")
    reorder_point: Optional[Decimal] = Field(None, ge=0, description="再订货点")
    unit: str = Field(default="件", max_length=20, description="单位")
    location: Optional[str] = Field(None, max_length=100, description="库位")
    batch_no: Optional[str] = Field(None, max_length=50, description="批次号")
    production_date: Optional[datetime] = Field(None, description="生产日期")
    expiry_date: Optional[datetime] = Field(None, description="过期日期")
    status: str = Field(
        default="normal",
        description="状态: normal-正常, low-低库存, over-超储, frozen-冻结",
    )
    remark: Optional[str] = Field(None, max_length=200, description="备注")


class InventoryCreate(InventoryBase, BaseCreateSchema):
    """创建库存 Schema"""

    pass


class InventoryUpdate(BaseUpdateSchema):
    """更新库存 Schema"""

    product_id: Optional[int] = None
    warehouse_id: Optional[int] = None
    current_quantity: Optional[Decimal] = Field(None, ge=0)
    available_quantity: Optional[Decimal] = None
    reserved_quantity: Optional[Decimal] = Field(None, ge=0)
    min_stock: Optional[Decimal] = Field(None, ge=0)
    max_stock: Optional[Decimal] = Field(None, ge=0)
    safety_stock: Optional[Decimal] = Field(None, ge=0)
    reorder_point: Optional[Decimal] = Field(None, ge=0)
    unit: Optional[str] = Field(None, max_length=20)
    location: Optional[str] = Field(None, max_length=100)
    batch_no: Optional[str] = Field(None, max_length=50)
    production_date: Optional[datetime] = None
    expiry_date: Optional[datetime] = None
    status: Optional[str] = None
    remark: Optional[str] = Field(None, max_length=200)


class InventoryInDB(InventoryBase):
    """数据库中的库存 Schema"""

    id: int
    last_check_date: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class InventoryResponse(InventoryInDB, BaseResponseSchema):
    """库存响应 Schema"""

    pass


class InventoryWithProduct(InventoryResponse):
    """包含产品信息的库存响应"""

    product_name: Optional[str] = None
    product_code: Optional[str] = None
    product_specification: Optional[str] = None


class InventoryListResponse(PaginatedResponse):
    """库存列表响应"""

    data: List[InventoryResponse]


class InventorySearchParams(BaseSchema):
    """库存搜索参数"""

    product_id: Optional[int] = None
    warehouse_id: Optional[int] = None
    status: Optional[str] = None
    batch_no: Optional[str] = None
    keyword: Optional[str] = None


class InventoryCheckRequest(BaseSchema):
    """库存盘点请求"""

    actual_quantity: Decimal = Field(..., ge=0, description="实际数量")
    check_by: int = Field(..., description="盘点人ID")
    remark: Optional[str] = Field(None, max_length=200, description="备注")


class InventoryAdjustmentRequest(BaseSchema):
    """库存调整请求"""

    adjustment_type: str = Field(
        ..., description="调整类型: increase-增加, decrease-减少, correction-纠错"
    )
    quantity: Decimal = Field(..., gt=0, description="调整数量")
    reason: str = Field(..., max_length=200, description="调整原因")
    adjusted_by: int = Field(..., description="调整人ID")


class InventoryTransferRequest(BaseSchema):
    """库存调拨请求"""

    from_warehouse_id: int = Field(..., description="源仓库ID")
    to_warehouse_id: int = Field(..., description="目标仓库ID")
    quantity: Decimal = Field(..., gt=0, description="调拨数量")
    remark: Optional[str] = Field(None, max_length=200, description="备注")
    transferred_by: int = Field(..., description="调拨人ID")


class InventoryWarningItem(BaseSchema):
    """库存预警项"""

    inventory_id: int
    product_id: int
    product_name: str
    product_code: Optional[str]
    current_quantity: Decimal
    min_stock: Optional[Decimal]
    safety_stock: Optional[Decimal]
    warning_type: str = Field(
        ..., description="预警类型: low-低库存, over-超储, expired-过期"
    )


class InventoryStatistics(BaseSchema):
    """库存统计"""

    total_products: int = Field(..., description="产品总数")
    total_quantity: Decimal = Field(..., description="总库存数量")
    total_amount: Decimal = Field(..., description="总库存金额")
    low_stock_count: int = Field(..., description="低库存数量")
    over_stock_count: int = Field(..., description="超储数量")
    normal_count: int = Field(..., description="正常库存数量")
