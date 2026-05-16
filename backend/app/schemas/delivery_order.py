# -*- coding: utf-8 -*-
"""
送货单 Schema 模块
"""

from datetime import date, datetime
from decimal import Decimal
from typing import List, Optional

from pydantic import Field, field_validator, model_validator

from .base import (
    BaseCreateSchema,
    BaseResponseSchema,
    BaseSchema,
    BaseUpdateSchema,
    PaginatedResponse,
)
from .product import ProductResponse


class DeliveryOrderItemBase(BaseSchema):
    """送货单明细基础 Schema"""

    product_id: int = Field(..., description="产品ID")
    product_name: Optional[str] = Field(None, description="产品名称（快照）")
    specification: Optional[str] = Field(None, description="规格型号（快照）")
    quantity: Decimal = Field(..., gt=0, description="数量")
    unit: str = Field(default="件", max_length=20, description="单位")
    unit_price: Decimal = Field(..., ge=0, description="单价")
    amount: Optional[Decimal] = Field(None, description="金额")
    remark: Optional[str] = Field(None, max_length=200, description="备注")
    sort_order: int = Field(default=0, description="排序号")

    @model_validator(mode="after")
    def calculate_amount(self):
        """自动计算金额"""
        if self.amount is None and self.quantity and self.unit_price is not None:
            self.amount = (self.quantity * self.unit_price).quantize(Decimal("0.01"))
        return self


class DeliveryOrderItemCreate(DeliveryOrderItemBase, BaseCreateSchema):
    """创建送货单明细 Schema"""

    pass


class DeliveryOrderItemUpdate(BaseUpdateSchema):
    """更新送货单明细 Schema"""

    product_id: Optional[int] = None
    product_name: Optional[str] = Field(None, max_length=200)
    specification: Optional[str] = Field(None, max_length=200)
    quantity: Optional[Decimal] = Field(None, gt=0)
    unit: Optional[str] = Field(None, max_length=20)
    unit_price: Optional[Decimal] = Field(None, ge=0)
    amount: Optional[Decimal] = None
    remark: Optional[str] = Field(None, max_length=200)
    sort_order: Optional[int] = None


class DeliveryOrderItemInDB(DeliveryOrderItemBase):
    """数据库中的送货单明细 Schema"""

    id: int
    delivery_order_id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class DeliveryOrderItemResponse(DeliveryOrderItemInDB, BaseResponseSchema):
    """送货单明细响应 Schema"""

    product: Optional[ProductResponse] = None


class DeliveryOrderBase(BaseSchema):
    """送货单基础 Schema"""

    customer_id: int = Field(..., description="客户ID")
    order_date: date = Field(default_factory=date.today, description="送货日期")
    delivery_date: Optional[date] = Field(None, description="实际送货日期")
    order_no: Optional[str] = Field(None, max_length=50, description="送货单号")
    reference_no: Optional[str] = Field(None, max_length=50, description="参考单号")
    customer_order_no: Optional[str] = Field(
        None, max_length=50, description="客户订单号"
    )
    contact_person: Optional[str] = Field(None, max_length=50, description="联系人")
    phone: Optional[str] = Field(None, max_length=20, description="联系电话")
    delivery_address: Optional[str] = Field(
        None, max_length=200, description="送货地址"
    )
    total_amount: Optional[Decimal] = Field(None, ge=0, description="总金额")
    total_quantity: Optional[Decimal] = Field(None, ge=0, description="总数量")
    remark: Optional[str] = Field(None, max_length=500, description="备注")
    status: str = Field(
        default="draft",
        description="状态: draft-草稿, confirmed-已确认, cancelled-已取消",
    )
    created_by: Optional[int] = Field(None, description="创建人ID")
    submitted_at: Optional[datetime] = Field(None, description="提交时间")
    confirmed_at: Optional[datetime] = Field(None, description="确认时间")

    @field_validator("order_date", mode="before")
    @classmethod
    def parse_order_date(cls, value):
        """解析多种日期格式"""
        if value is None:
            return date.today()
        if isinstance(value, date) and not isinstance(value, datetime):
            return value
        if isinstance(value, datetime):
            return value.date()
        if isinstance(value, str):
            # 尝试解析 ISO 格式 (2024-01-15T10:30:00 或 2024-01-15)
            try:
                if "T" in value:
                    # ISO datetime format
                    return datetime.fromisoformat(value.replace("Z", "+00:00")).date()
                else:
                    # Simple date format
                    return datetime.strptime(value, "%Y-%m-%d").date()
            except ValueError:
                pass
        return value


class DeliveryOrderCreate(DeliveryOrderBase, BaseCreateSchema):
    """创建送货单 Schema"""

    items: List[DeliveryOrderItemCreate] = Field(default=[], description="送货单明细")


class DeliveryOrderUpdate(BaseUpdateSchema):
    """更新送货单 Schema"""

    customer_id: Optional[int] = None
    order_date: Optional[date] = None
    delivery_date: Optional[date] = None
    order_no: Optional[str] = Field(None, max_length=50)
    reference_no: Optional[str] = Field(None, max_length=50)
    customer_order_no: Optional[str] = Field(None, max_length=50)
    contact_person: Optional[str] = Field(None, max_length=50)
    phone: Optional[str] = Field(None, max_length=20)
    delivery_address: Optional[str] = Field(None, max_length=200)
    total_amount: Optional[Decimal] = Field(None, ge=0)
    total_quantity: Optional[Decimal] = Field(None, ge=0)
    remark: Optional[str] = Field(None, max_length=500)
    status: Optional[str] = None
    items: Optional[List[DeliveryOrderItemUpdate]] = None


class DeliveryOrderInDB(DeliveryOrderBase):
    """数据库中的送货单 Schema"""

    id: int
    total_amount: Decimal
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
        json_encoders = {Decimal: lambda v: float(v)}  # Decimal 序列化为 float


class DeliveryOrderResponse(DeliveryOrderInDB, BaseResponseSchema):
    """送货单响应 Schema"""

    pass


class DeliveryOrderWithItems(DeliveryOrderResponse):
    """包含明细的送货单响应"""

    items: List[DeliveryOrderItemResponse] = []


class DeliveryOrderListResponse(PaginatedResponse):
    """送货单列表响应"""

    data: List[DeliveryOrderResponse]


class DeliveryOrderSearchParams(BaseSchema):
    """送货单搜索参数"""

    customer_id: Optional[int] = None
    start_date: Optional[date] = Field(None, description="开始日期")
    end_date: Optional[date] = Field(None, description="结束日期")
    status: Optional[str] = None
    keyword: Optional[str] = None

    @field_validator("start_date", "end_date", mode="before")
    @classmethod
    def parse_date(cls, value):
        """解析多种日期格式"""
        if value is None:
            return None
        if isinstance(value, date) and not isinstance(value, datetime):
            return value
        if isinstance(value, datetime):
            return value.date()
        if isinstance(value, str):
            try:
                if "T" in value:
                    return datetime.fromisoformat(value.replace("Z", "+00:00")).date()
                else:
                    return datetime.strptime(value, "%Y-%m-%d").date()
            except ValueError:
                pass
        return value


class DeliveryOrderSubmitRequest(BaseSchema):
    """提交送货单请求"""

    submitted_by: int = Field(..., description="提交人ID")


class DeliveryOrderConfirmRequest(BaseSchema):
    """确认送货单请求"""

    confirmed_by: int = Field(..., description="确认人ID")


class DeliveryOrderCancelRequest(BaseSchema):
    """取消送货单请求"""

    reason: Optional[str] = Field(None, max_length=200, description="取消原因")


class DeliveryOrderStatistics(BaseSchema):
    """送货单统计"""

    total_count: int = Field(..., description="总数量")
    total_amount: Decimal = Field(..., description="总金额")
    draft_count: int = Field(..., description="草稿数量")
    confirmed_count: int = Field(..., description="已确认数量")
    cancelled_count: int = Field(..., description="已取消数量")
