# -*- coding: utf-8 -*-
"""
对账单 Schema 模块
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


class StatementItemBase(BaseSchema):
    """对账单明细基础 Schema"""

    delivery_order_id: int = Field(..., description="送货单ID")
    delivery_no: Optional[str] = Field(None, max_length=50, description="送货单号")
    delivery_date: Optional[date] = Field(None, description="送货日期")
    product_name: Optional[str] = Field(None, max_length=200, description="产品名称")
    specification: Optional[str] = Field(None, max_length=200, description="规格型号")
    quantity: Decimal = Field(..., gt=0, description="数量")
    unit: Optional[str] = Field(None, max_length=20, description="单位")
    unit_price: Decimal = Field(..., ge=0, description="单价")
    amount: Decimal = Field(..., description="金额")
    remark: Optional[str] = Field(None, max_length=200, description="备注")
    sort_order: int = Field(default=0, description="排序号")


class StatementItemCreate(StatementItemBase, BaseCreateSchema):
    """创建对账单明细 Schema"""

    pass


class StatementItemResponse(StatementItemBase, BaseResponseSchema):
    """对账单明细响应 Schema"""

    id: int
    statement_id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class StatementBase(BaseSchema):
    """对账单基础 Schema"""

    customer_id: int = Field(..., description="客户ID")
    statement_no: Optional[str] = Field(None, max_length=50, description="对账单号")
    period_start: date = Field(..., description="开始日期")
    period_end: date = Field(..., description="结束日期")
    # 别名字段，用于兼容测试期望的字段名
    start_date: Optional[date] = Field(None, description="开始日期(别名)")
    end_date: Optional[date] = Field(None, description="结束日期(别名)")
    year: Optional[int] = Field(None, description="年份")
    month: Optional[int] = Field(None, ge=1, le=12, description="月份")

    @model_validator(mode="before")
    @classmethod
    def calculate_year_month(cls, data):
        """自动从 period_start 计算 year 和 month，并同步别名字段"""
        if isinstance(data, dict):
            # 同步 period_start 和 start_date
            if data.get("period_start") and not data.get("start_date"):
                data["start_date"] = data["period_start"]
            elif data.get("start_date") and not data.get("period_start"):
                data["period_start"] = data["start_date"]

            # 同步 period_end 和 end_date
            if data.get("period_end") and not data.get("end_date"):
                data["end_date"] = data["period_end"]
            elif data.get("end_date") and not data.get("period_end"):
                data["period_end"] = data["end_date"]

            # 如果提供了 period_start 但没有 year/month，自动计算
            period_start = data.get("period_start")
            if period_start and "year" not in data:
                if isinstance(period_start, str):
                    # 解析 ISO 格式日期
                    try:
                        from datetime import datetime

                        dt = datetime.fromisoformat(
                            period_start.replace("Z", "+00:00").replace("+00:00", "")
                        )
                        data["year"] = dt.year
                    except:
                        pass
                elif hasattr(period_start, "year"):
                    data["year"] = period_start.year

            if period_start and "month" not in data:
                if isinstance(period_start, str):
                    try:
                        from datetime import datetime

                        dt = datetime.fromisoformat(
                            period_start.replace("Z", "+00:00").replace("+00:00", "")
                        )
                        data["month"] = dt.month
                    except:
                        pass
                elif hasattr(period_start, "month"):
                    data["month"] = period_start.month
        return data

    @field_validator("period_start", "period_end", mode="before")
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

    opening_balance: Decimal = Field(default=0, description="期初欠款")
    current_amount: Decimal = Field(default=0, description="本期金额")
    total_receivable: Decimal = Field(default=0, description="应收合计")
    received_amount: Decimal = Field(default=0, description="已收金额")
    closing_balance: Decimal = Field(default=0, description="期末欠款")
    delivery_count: int = Field(default=0, description="送货单数量")
    contact_person: Optional[str] = Field(None, max_length=50, description="联系人")
    phone: Optional[str] = Field(None, max_length=20, description="联系电话")
    address: Optional[str] = Field(None, max_length=200, description="地址")
    remark: Optional[str] = Field(None, max_length=500, description="备注")
    status: str = Field(
        default="draft",
        description="状态: draft-草稿, confirmed-已确认, sent-已发送, settled-已结清",
    )
    created_by: Optional[int] = Field(None, description="创建人ID")
    confirmed_by: Optional[int] = Field(None, description="确认人ID")
    confirmed_at: Optional[datetime] = Field(None, description="确认时间")
    sent_at: Optional[datetime] = Field(None, description="发送时间")
    settled_at: Optional[datetime] = Field(None, description="结清时间")

    @field_validator("period_start", "period_end", mode="before")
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

    @model_validator(mode="before")
    @classmethod
    def calculate_year_month(cls, data):
        """自动从 period_start 计算 year 和 month"""
        if isinstance(data, dict):
            # 如果提供了 period_start 但没有 year/month，自动计算
            period_start = data.get("period_start")
            if period_start and not data.get("year"):
                if isinstance(period_start, str):
                    try:
                        dt = datetime.fromisoformat(
                            period_start.replace("Z", "+00:00").replace("+00:00", "")
                        )
                        data["year"] = dt.year
                    except:
                        pass
                elif hasattr(period_start, "year"):
                    data["year"] = period_start.year

            if period_start and not data.get("month"):
                if isinstance(period_start, str):
                    try:
                        dt = datetime.fromisoformat(
                            period_start.replace("Z", "+00:00").replace("+00:00", "")
                        )
                        data["month"] = dt.month
                    except:
                        pass
                elif hasattr(period_start, "month"):
                    data["month"] = period_start.month
        return data


class StatementCreate(StatementBase, BaseCreateSchema):
    """创建对账单 Schema"""

    item_ids: Optional[List[int]] = Field(
        default=[], description="关联的送货单明细ID列表"
    )
    delivery_order_ids: Optional[List[int]] = Field(
        default=[], description="关联的送货单ID列表"
    )


class StatementUpdate(BaseUpdateSchema):
    """更新对账单 Schema"""

    period_start: Optional[date] = None
    period_end: Optional[date] = None
    opening_balance: Optional[Decimal] = None
    current_amount: Optional[Decimal] = None
    total_receivable: Optional[Decimal] = None
    received_amount: Optional[Decimal] = None
    closing_balance: Optional[Decimal] = None
    contact_person: Optional[str] = Field(None, max_length=50)
    phone: Optional[str] = Field(None, max_length=20)
    address: Optional[str] = Field(None, max_length=200)
    remark: Optional[str] = Field(None, max_length=500)
    item_ids: Optional[List[int]] = None

    @field_validator("period_start", "period_end", mode="before")
    @classmethod
    def parse_update_date(cls, value):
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
                return datetime.strptime(value, "%Y-%m-%d").date()
            except ValueError:
                pass
        return value


class StatementInDB(StatementBase):
    """数据库中的对账单 Schema"""

    id: int
    year: int
    month: int
    opening_balance: Decimal
    current_amount: Decimal
    total_receivable: Decimal
    received_amount: Decimal
    closing_balance: Decimal
    total_amount: Decimal
    delivery_count: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class StatementResponse(StatementInDB, BaseResponseSchema):
    """对账单响应 Schema"""

    pass


class StatementWithItems(StatementResponse):
    """包含明细的对账单响应"""

    items: List[dict] = []


class StatementWithCustomer(StatementWithItems):
    """包含客户信息的对账单响应"""

    customer_name: str
    customer_code: Optional[str] = None


class StatementListResponse(PaginatedResponse):
    """对账单列表响应"""

    data: List[StatementResponse]


class StatementSearchParams(BaseSchema):
    """对账单搜索参数"""

    customer_id: Optional[int] = None
    year: Optional[int] = None
    month: Optional[int] = None
    status: Optional[str] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    keyword: Optional[str] = None


class StatementPreviewRequest(BaseSchema):
    """对账单预览请求"""

    customer_id: int = Field(..., description="客户ID")
    period_start: date = Field(..., description="开始日期")
    period_end: date = Field(..., description="结束日期")
    start_date: Optional[date] = Field(None, description="开始日期(别名)")
    end_date: Optional[date] = Field(None, description="结束日期(别名)")

    @model_validator(mode="before")
    @classmethod
    def sync_date_aliases(cls, data):
        if isinstance(data, dict):
            if data.get("start_date") and not data.get("period_start"):
                data["period_start"] = data["start_date"]
            if data.get("end_date") and not data.get("period_end"):
                data["period_end"] = data["end_date"]
        return data

    @field_validator(
        "period_start", "period_end", "start_date", "end_date", mode="before"
    )
    @classmethod
    def parse_preview_date(cls, value):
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
                return datetime.strptime(value, "%Y-%m-%d").date()
            except ValueError:
                pass
        return value


class StatementPreviewResponse(BaseSchema):
    """对账单预览响应"""

    customer_id: int
    customer_name: str
    period_start: date
    period_end: date
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    opening_balance: Decimal
    items: List[dict] = []
    current_amount: Decimal
    total_receivable: Decimal


class StatementExportRequest(BaseSchema):
    """对账单导出请求"""

    statement_id: int = Field(..., description="对账单ID")
    format: str = Field(default="excel", description="导出格式: excel, pdf")


class StatementConfirmRequest(BaseSchema):
    """对账单确认请求"""

    confirmed_by: int = Field(..., description="确认人ID")
    remark: Optional[str] = Field(None, max_length=200, description="备注")


class StatementSettleRequest(BaseSchema):
    """对账单结清请求"""

    received_amount: Decimal = Field(..., ge=0, description="收款金额")
    received_by: int = Field(..., description="收款人ID")
    received_at: datetime = Field(..., description="收款时间")
    receipt_no: Optional[str] = Field(None, max_length=50, description="收款单号")
    remark: Optional[str] = Field(None, max_length=200, description="备注")


class StatementStatistics(BaseSchema):
    """对账单统计"""

    total_statements: int = Field(..., description="对账单总数")
    total_receivable: Decimal = Field(..., description="应收总额")
    total_received: Decimal = Field(..., description="已收总额")
    total_outstanding: Decimal = Field(..., description="未收总额")
    draft_count: int = Field(..., description="草稿数量")
    confirmed_count: int = Field(..., description="已确认数量")
    settled_count: int = Field(..., description="已结清数量")
