# -*- coding: utf-8 -*-
"""
数据库模型定义
包含所有业务实体模型
"""

from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    event,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship, validates

from .base import BaseModel


class Customer(BaseModel):
    """客户模型"""

    __tablename__ = "customers"

    # 基本信息
    name: Mapped[str] = mapped_column(String(100), nullable=False, comment="客户名称")
    code: Mapped[Optional[str]] = mapped_column(
        String(50), nullable=True, unique=True, comment="客户编码"
    )
    contact_person: Mapped[Optional[str]] = mapped_column(
        String(50), nullable=True, comment="联系人"
    )
    phone: Mapped[Optional[str]] = mapped_column(
        String(20), nullable=True, comment="联系电话"
    )
    address: Mapped[Optional[str]] = mapped_column(Text, nullable=True, comment="地址")
    email: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True, comment="邮箱"
    )
    tax_number: Mapped[Optional[str]] = mapped_column(
        String(50), nullable=True, comment="税号"
    )
    bank_name: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True, comment="开户行"
    )
    bank_account: Mapped[Optional[str]] = mapped_column(
        String(50), nullable=True, comment="银行账号"
    )
    credit_limit: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(15, 2), nullable=True, comment="信用额度"
    )
    payment_terms: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True, comment="付款条件"
    )
    remark: Mapped[Optional[str]] = mapped_column(Text, nullable=True, comment="备注")

    # 状态
    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, nullable=False, comment="是否启用"
    )

    # 关系
    delivery_orders: Mapped[List["DeliveryOrder"]] = relationship(
        "DeliveryOrder", back_populates="customer"
    )
    statements: Mapped[List["Statement"]] = relationship(
        "Statement", back_populates="customer"
    )
    products: Mapped[List["Product"]] = relationship(
        "Product", back_populates="customer"
    )

    # 索引
    __table_args__ = (
        Index("idx_customer_name", "name"),
        Index("idx_customer_code", "code"),
        Index("idx_customer_active", "is_active"),
    )

    @validates("name")
    def validate_name(self, key, name):
        if not name or len(name.strip()) == 0:
            raise ValueError("客户名称不能为空")
        return name.strip()

    def to_dict(self):
        """转换为字典"""
        base = super().to_dict()
        base.update(
            {
                "name": self.name,
                "code": self.code,
                "contact_person": self.contact_person,
                "phone": self.phone,
                "address": self.address,
                "email": self.email,
                "tax_number": self.tax_number,
                "bank_name": self.bank_name,
                "bank_account": self.bank_account,
                "credit_limit": (
                    float(self.credit_limit) if self.credit_limit is not None else None
                ),
                "payment_terms": self.payment_terms,
                "remark": self.remark,
                "is_active": self.is_active,
            }
        )
        return base


class Supplier(BaseModel):
    """供应商模型"""

    __tablename__ = "suppliers"

    # 基本信息
    name: Mapped[str] = mapped_column(String(100), nullable=False, comment="供应商名称")
    contact_person: Mapped[Optional[str]] = mapped_column(
        String(50), nullable=True, comment="联系人"
    )
    phone: Mapped[Optional[str]] = mapped_column(
        String(20), nullable=True, comment="联系电话"
    )
    address: Mapped[Optional[str]] = mapped_column(Text, nullable=True, comment="地址")

    # 状态
    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, nullable=False, comment="是否启用"
    )

    # 关系
    products: Mapped[List["Product"]] = relationship(
        "Product", back_populates="default_supplier", lazy="dynamic"
    )

    # 索引
    __table_args__ = (
        Index("idx_supplier_name", "name"),
        Index("idx_supplier_active", "is_active"),
    )

    @validates("name")
    def validate_name(self, key, name):
        if not name or len(name.strip()) == 0:
            raise ValueError("供应商名称不能为空")
        return name.strip()

    def to_dict(self):
        """转换为字典"""
        base = super().to_dict()
        base.update(
            {
                "name": self.name,
                "contact_person": self.contact_person,
                "phone": self.phone,
                "address": self.address,
                "is_active": self.is_active,
            }
        )
        return base


class Product(BaseModel):
    """产品/物料模型"""

    __tablename__ = "products"

    # 基本信息
    name: Mapped[str] = mapped_column(String(200), nullable=False, comment="产品名称")
    product_code: Mapped[Optional[str]] = mapped_column(
        String(50), nullable=True, unique=True, comment="产品编号"
    )
    category: Mapped[Optional[str]] = mapped_column(
        String(50), nullable=True, comment="分类"
    )
    specification: Mapped[Optional[str]] = mapped_column(
        String(200), nullable=True, comment="规格型号"
    )
    unit: Mapped[str] = mapped_column(
        String(20), nullable=False, default="件", comment="单位"
    )

    # 价格
    purchase_price: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(15, 2), nullable=True, comment="采购价"
    )
    selling_price: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(15, 2), nullable=True, comment="销售价"
    )

    # 默认供应商
    default_supplier_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("suppliers.id"), nullable=True, comment="默认供应商ID"
    )
    customer_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("customers.id"), nullable=True, comment="客户ID"
    )

    # 状态
    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, nullable=False, comment="是否启用"
    )

    # 关系
    default_supplier: Mapped[Optional["Supplier"]] = relationship(
        "Supplier", back_populates="products"
    )
    customer: Mapped[Optional["Customer"]] = relationship(
        "Customer", back_populates="products"
    )
    inventory_items: Mapped[List["Inventory"]] = relationship(
        "Inventory", back_populates="product", lazy="dynamic"
    )
    delivery_items: Mapped[List["DeliveryOrderItem"]] = relationship(
        "DeliveryOrderItem", back_populates="product", lazy="dynamic"
    )

    # 索引
    __table_args__ = (
        Index("idx_product_name", "name"),
        Index("idx_product_code", "product_code"),
        Index("idx_product_customer", "customer_id"),
        Index("idx_product_category", "category"),
        Index("idx_product_active", "is_active"),
    )

    @validates("name")
    def validate_name(self, key, name):
        if not name or len(name.strip()) == 0:
            raise ValueError("产品名称不能为空")
        return name.strip()

    @validates("purchase_price", "selling_price")
    def validate_price(self, key, price):
        if price is not None and price < 0:
            raise ValueError(f"{key}不能为负数")
        return price

    @property
    def code(self):
        return self.product_code

    @property
    def unit_price(self):
        return self.selling_price

    @property
    def cost_price(self):
        return self.purchase_price

    @property
    def remarks(self):
        return None

    def to_dict(self):
        """转换为字典"""
        base = super().to_dict()
        base.update(
            {
                "name": self.name,
                "product_code": self.product_code,
                "category": self.category,
                "specification": self.specification,
                "unit": self.unit,
                "purchase_price": (
                    float(self.purchase_price) if self.purchase_price else None
                ),
                "selling_price": (
                    float(self.selling_price) if self.selling_price else None
                ),
                "default_supplier_id": self.default_supplier_id,
                "customer_id": self.customer_id,
                "is_active": self.is_active,
            }
        )
        return base


class Inventory(BaseModel):
    """库存模型"""

    __tablename__ = "inventory"

    # 关联产品
    product_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("products.id"),
        nullable=False,
        unique=True,
        comment="产品ID",
    )

    # 库存信息
    quantity: Mapped[Decimal] = mapped_column(
        Numeric(15, 3), nullable=False, default=0, comment="当前库存数量"
    )
    location: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True, comment="存放位置"
    )

    # 库存预警
    min_quantity: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(15, 3), nullable=True, comment="最小库存量"
    )
    max_quantity: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(15, 3), nullable=True, comment="最大库存量"
    )

    # 最后更新时间
    last_updated: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=datetime.utcnow, comment="最后更新时间"
    )

    # 关系
    product: Mapped["Product"] = relationship(
        "Product", back_populates="inventory_items"
    )

    # 索引
    __table_args__ = (
        Index("idx_inventory_product", "product_id"),
        Index("idx_inventory_quantity", "quantity"),
    )

    @validates("quantity")
    def validate_quantity(self, key, quantity):
        if quantity is None:
            return 0
        if quantity < 0:
            raise ValueError("库存数量不能为负数")
        return quantity

    @property
    def is_low_stock(self):
        """是否库存不足"""
        if self.min_quantity is None:
            return False
        return self.quantity < self.min_quantity

    @property
    def is_overstock(self):
        """是否库存过剩"""
        if self.max_quantity is None:
            return False
        return self.quantity > self.max_quantity

    def to_dict(self):
        """转换为字典"""
        base = super().to_dict()
        base.update(
            {
                "product_id": self.product_id,
                "quantity": float(self.quantity),
                "location": self.location,
                "min_quantity": float(self.min_quantity) if self.min_quantity else None,
                "max_quantity": float(self.max_quantity) if self.max_quantity else None,
                "last_updated": (
                    self.last_updated.isoformat() if self.last_updated else None
                ),
                "is_low_stock": self.is_low_stock,
                "is_overstock": self.is_overstock,
            }
        )
        return base


class DeliveryOrder(BaseModel):
    """送货单模型"""

    __tablename__ = "delivery_orders"

    # 单号（唯一）
    order_no: Mapped[str] = mapped_column(
        String(50), nullable=False, unique=True, comment="送货单号"
    )

    # 关联客户
    customer_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("customers.id"), nullable=False, comment="客户ID"
    )

    # 日期信息
    order_date: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=datetime.utcnow, comment="订单日期"
    )
    delivery_date: Mapped[Optional[datetime]] = mapped_column(
        DateTime, nullable=True, comment="实际送货日期"
    )

    # 状态: draft(草稿), confirmed(已确认), cancelled(已取消)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="draft", comment="状态"
    )

    # 金额
    total_amount: Mapped[Decimal] = mapped_column(
        Numeric(15, 2), nullable=False, default=0, comment="总金额"
    )

    # 创建人
    created_by: Mapped[Optional[str]] = mapped_column(
        String(50), nullable=True, comment="创建人"
    )

    # 备注
    remark: Mapped[Optional[str]] = mapped_column(Text, nullable=True, comment="备注")

    # 关系
    customer: Mapped["Customer"] = relationship(
        "Customer", back_populates="delivery_orders"
    )
    items: Mapped[List["DeliveryOrderItem"]] = relationship(
        "DeliveryOrderItem",
        back_populates="delivery_order",
        cascade="all, delete-orphan",
    )

    # 索引
    __table_args__ = (
        Index("idx_delivery_order_no", "order_no"),
        Index("idx_delivery_customer", "customer_id"),
        Index("idx_delivery_status", "status"),
        Index("idx_delivery_date", "order_date"),
    )

    @validates("order_no")
    def validate_order_no(self, key, order_no):
        if not order_no or len(order_no.strip()) == 0:
            raise ValueError("送货单号不能为空")
        return order_no.strip()

    @validates("status")
    def validate_status(self, key, status):
        allowed = [
            "draft",
            "confirmed",
            "cancelled",
            "pending",
            "processing",
            "delivered",
            "reconciled",
        ]
        if status not in allowed:
            raise ValueError(f'无效的状态，允许的值为: {", ".join(allowed)}')
        return status

    def calculate_total(self):
        """计算总金额"""
        total = sum(item.amount for item in self.items)
        self.total_amount = total
        return total

    def to_dict(self):
        """转换为字典"""
        base = super().to_dict()
        base.update(
            {
                "order_no": self.order_no,
                "customer_id": self.customer_id,
                "order_date": self.order_date.isoformat() if self.order_date else None,
                "delivery_date": (
                    self.delivery_date.isoformat() if self.delivery_date else None
                ),
                "status": self.status,
                "total_amount": float(self.total_amount) if self.total_amount else 0,
                "created_by": self.created_by,
                "remark": self.remark,
                "customer": self.customer.to_dict() if self.customer else None,
            }
        )
        return base


class DeliveryOrderItem(BaseModel):
    """送货单明细模型"""

    __tablename__ = "delivery_order_items"

    # 关联送货单
    delivery_order_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("delivery_orders.id"), nullable=False, comment="送货单ID"
    )

    # 关联产品
    product_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("products.id"), nullable=False, comment="产品ID"
    )

    # 数量
    quantity: Mapped[Decimal] = mapped_column(
        Numeric(15, 3), nullable=False, comment="数量"
    )

    # 单价
    unit_price: Mapped[Decimal] = mapped_column(
        Numeric(15, 2), nullable=False, comment="单价"
    )

    # 金额（计算字段）
    amount: Mapped[Decimal] = mapped_column(
        Numeric(15, 2), nullable=False, comment="金额"
    )

    # 备注
    remark: Mapped[Optional[str]] = mapped_column(Text, nullable=True, comment="备注")

    # 关系
    delivery_order: Mapped["DeliveryOrder"] = relationship(
        "DeliveryOrder", back_populates="items"
    )
    product: Mapped["Product"] = relationship(
        "Product", back_populates="delivery_items"
    )

    # 索引
    __table_args__ = (
        Index("idx_delivery_item_order", "delivery_order_id"),
        Index("idx_delivery_item_product", "product_id"),
    )

    @validates("quantity")
    def validate_quantity(self, key, quantity):
        if quantity is None or quantity <= 0:
            raise ValueError("数量必须大于0")
        return quantity

    @validates("unit_price")
    def validate_unit_price(self, key, unit_price):
        if unit_price is None or unit_price < 0:
            raise ValueError("单价不能为负数")
        return unit_price

    @staticmethod
    def calculate_amount(quantity, unit_price):
        """计算金额"""
        return quantity * unit_price

    def __init__(self, **kwargs):
        # 自动计算金额
        if "amount" not in kwargs or kwargs.get("amount") is None:
            quantity = kwargs.get("quantity", 0)
            unit_price = kwargs.get("unit_price", 0)
            kwargs["amount"] = self.calculate_amount(quantity, unit_price)
        super().__init__(**kwargs)

    def to_dict(self):
        """转换为字典"""
        base = super().to_dict()
        base.update(
            {
                "delivery_order_id": self.delivery_order_id,
                "product_id": self.product_id,
                "quantity": float(self.quantity),
                "unit_price": float(self.unit_price),
                "amount": float(self.amount),
                "remark": self.remark,
                "product": self.product.to_dict() if self.product else None,
            }
        )
        return base


class Statement(BaseModel):
    """对账单模型"""

    __tablename__ = "statements"

    # 单号（唯一）
    statement_no: Mapped[str] = mapped_column(
        String(50), nullable=False, unique=True, comment="对账单号"
    )

    # 关联客户
    customer_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("customers.id"), nullable=False, comment="客户ID"
    )

    # 对账期间
    period_start: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, comment="对账开始日期"
    )
    period_end: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, comment="对账结束日期"
    )
    year: Mapped[int] = mapped_column(Integer, nullable=False, comment="年份")
    month: Mapped[int] = mapped_column(Integer, nullable=False, comment="月份")

    # 金额
    opening_balance: Mapped[Decimal] = mapped_column(
        Numeric(15, 2), nullable=False, default=0, comment="期初欠款"
    )
    current_amount: Mapped[Decimal] = mapped_column(
        Numeric(15, 2), nullable=False, default=0, comment="本期金额"
    )
    total_receivable: Mapped[Decimal] = mapped_column(
        Numeric(15, 2), nullable=False, default=0, comment="应收合计"
    )
    received_amount: Mapped[Decimal] = mapped_column(
        Numeric(15, 2), nullable=False, default=0, comment="已收金额"
    )
    closing_balance: Mapped[Decimal] = mapped_column(
        Numeric(15, 2), nullable=False, default=0, comment="期末欠款"
    )
    total_amount: Mapped[Decimal] = mapped_column(
        Numeric(15, 2), nullable=False, default=0, comment="总金额"
    )
    delivery_count: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, comment="送货单数量"
    )

    # 状态: draft(草稿), confirmed(已确认), paid(已付款)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="draft", comment="状态"
    )

    # 确认日期
    confirmed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime, nullable=True, comment="确认时间"
    )
    confirmed_by: Mapped[Optional[str]] = mapped_column(
        String(50), nullable=True, comment="确认人"
    )

    # 发送日期
    sent_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime, nullable=True, comment="发送时间"
    )
    sent_by: Mapped[Optional[str]] = mapped_column(
        String(50), nullable=True, comment="发送人"
    )

    # 结清日期
    settled_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime, nullable=True, comment="结清时间"
    )
    settled_by: Mapped[Optional[str]] = mapped_column(
        String(50), nullable=True, comment="结清人"
    )

    # 备注
    remark: Mapped[Optional[str]] = mapped_column(Text, nullable=True, comment="备注")

    # 创建人
    created_by: Mapped[Optional[str]] = mapped_column(
        String(50), nullable=True, comment="创建人"
    )

    # 关系
    customer: Mapped["Customer"] = relationship("Customer", back_populates="statements")

    # 索引
    __table_args__ = (
        Index("idx_statement_no", "statement_no"),
        Index("idx_statement_customer", "customer_id"),
        Index("idx_statement_period", "period_start", "period_end"),
        Index("idx_statement_status", "status"),
    )

    @validates("statement_no")
    def validate_statement_no(self, key, statement_no):
        if not statement_no or len(statement_no.strip()) == 0:
            raise ValueError("对账单号不能为空")
        return statement_no.strip()

    @validates("status")
    def validate_status(self, key, status):
        allowed = ["draft", "confirmed", "sent", "settled", "paid"]
        if status not in allowed:
            raise ValueError(f'无效的状态，允许的值为: {", ".join(allowed)}')
        return status

    def __init__(self, **kwargs):
        period_start = kwargs.get("period_start")
        if period_start is not None:
            kwargs.setdefault("year", period_start.year)
            kwargs.setdefault("month", period_start.month)
        super().__init__(**kwargs)

    @validates("period_end")
    def validate_period(self, key, period_end):
        """验证对账期间"""
        # 注意：这里只是验证单个字段，完整的验证需要在模型层面进行
        return period_end

    # 兼容性属性
    @property
    def start_date(self):
        """兼容返回 period_start"""
        return (
            self.period_start.date()
            if isinstance(self.period_start, datetime)
            else self.period_start
        )

    @property
    def end_date(self):
        """兼容返回 period_end"""
        return (
            self.period_end.date()
            if isinstance(self.period_end, datetime)
            else self.period_end
        )

    def to_dict(self):
        """转换为字典"""
        base = super().to_dict()
        base.update(
            {
                "statement_no": self.statement_no,
                "customer_id": self.customer_id,
                "period_start": (
                    self.period_start.isoformat() if self.period_start else None
                ),
                "period_end": self.period_end.isoformat() if self.period_end else None,
                "year": self.year,
                "month": self.month,
                "opening_balance": (
                    float(self.opening_balance) if self.opening_balance else 0
                ),
                "current_amount": (
                    float(self.current_amount) if self.current_amount else 0
                ),
                "total_receivable": (
                    float(self.total_receivable) if self.total_receivable else 0
                ),
                "received_amount": (
                    float(self.received_amount) if self.received_amount else 0
                ),
                "closing_balance": (
                    float(self.closing_balance) if self.closing_balance else 0
                ),
                "delivery_count": self.delivery_count,
                "total_amount": float(self.total_amount) if self.total_amount else 0,
                "status": self.status,
                "confirmed_at": (
                    self.confirmed_at.isoformat() if self.confirmed_at else None
                ),
                "confirmed_by": self.confirmed_by,
                "sent_at": self.sent_at.isoformat() if self.sent_at else None,
                "sent_by": self.sent_by,
                "settled_at": self.settled_at.isoformat() if self.settled_at else None,
                "settled_by": self.settled_by,
                "remark": self.remark,
                "customer": self.customer.to_dict() if self.customer else None,
            }
        )
        return base


# 监听 Statement 的验证事件
@event.listens_for(Statement, "before_insert")
@event.listens_for(Statement, "before_update")
def validate_statement_period(mapper, connection, target):
    """验证对账单期间"""
    if target.period_start and target.period_end:
        if target.period_end < target.period_start:
            raise ValueError("对账结束日期不能早于开始日期")
