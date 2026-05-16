# -*- coding: utf-8 -*-
"""
往来账（应收账款）管理 API 路由
"""

from datetime import date, datetime
from decimal import Decimal
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.models import (
    Customer,
    DeliveryOrder,
    DeliveryOrderItem,
    Product,
    Statement,
)
from app.schemas.customer import CustomerSummary

router = APIRouter()


@router.get("/summary")
async def get_ledger_summary(
    sort_by: str = Query(
        "amount", description="排序方式: amount-欠款金额, name-客户名称"
    ),
    order: str = Query("desc", description="排序方向: asc-升序, desc-降序"),
    db: AsyncSession = Depends(get_db),
):
    """
    获取客户欠款总览

    返回所有客户的欠款汇总信息，按欠款金额排序
    """
    # 获取所有客户
    result = await db.execute(select(Customer).where(Customer.is_active == True))
    customers = result.scalars().all()

    summary_list = []

    for customer in customers:
        # 计算期初欠款（已结算的对账单期末欠款之和）
        result = await db.execute(
            select(func.sum(Statement.closing_balance)).where(
                and_(
                    Statement.customer_id == customer.id, Statement.status == "settled"
                )
            )
        )
        opening_balance = result.scalar() or Decimal("0")

        # 计算本期发生（期间内送货单金额）
        result = await db.execute(
            select(func.sum(DeliveryOrder.total_amount)).where(
                and_(
                    DeliveryOrder.customer_id == customer.id,
                    DeliveryOrder.status != "cancelled",
                )
            )
        )
        current_amount = result.scalar() or Decimal("0")

        # 计算本期收款（对账单已收金额）
        result = await db.execute(
            select(func.sum(Statement.received_amount)).where(
                and_(
                    Statement.customer_id == customer.id, Statement.status == "settled"
                )
            )
        )
        received_amount = result.scalar() or Decimal("0")

        # 计算期末欠款
        closing_balance = opening_balance + current_amount - received_amount

        # 只有有欠款的客户才显示
        if closing_balance != 0 or current_amount > 0:
            summary_list.append(
                {
                    "customer_id": customer.id,
                    "customer_name": customer.name,
                    "customer_code": customer.code,
                    "contact_person": customer.contact_person,
                    "phone": customer.phone,
                    "opening_balance": opening_balance,
                    "current_amount": current_amount,
                    "received_amount": received_amount,
                    "closing_balance": closing_balance,
                }
            )

    # 排序
    reverse = order == "desc"
    if sort_by == "amount":
        summary_list.sort(key=lambda x: x["closing_balance"], reverse=reverse)
    elif sort_by == "name":
        summary_list.sort(key=lambda x: x["customer_name"], reverse=reverse)

    return {
        "total_count": len(summary_list),
        "total_outstanding": sum(item["closing_balance"] for item in summary_list),
        "customers": summary_list,
    }


@router.get("/{customer_id}")
async def get_customer_ledger(
    customer_id: int,
    start_date: Optional[date] = Query(None, description="开始日期"),
    end_date: Optional[date] = Query(None, description="结束日期"),
    db: AsyncSession = Depends(get_db),
):
    """
    获取客户往来账明细

    返回指定客户的详细往来账记录（期初、本期发生、期末欠款）
    """
    # 验证客户存在
    customer = await db.scalar(select(Customer).where(Customer.id == customer_id))
    if not customer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=f"客户ID {customer_id} 不存在"
        )

    # 如果没有指定日期范围，使用本月
    if not end_date:
        end_date = date.today()
    if not start_date:
        start_date = date(end_date.year, end_date.month, 1)

    # 计算期初欠款（指定期间之前的欠款）
    result = await db.execute(
        select(func.sum(Statement.closing_balance)).where(
            and_(
                Statement.customer_id == customer_id,
                Statement.end_date < start_date,
                Statement.status != "cancelled",
            )
        )
    )
    opening_balance = result.scalar() or Decimal("0")

    # 获取期间内的送货单（明细）
    result = await db.execute(
        select(DeliveryOrder)
        .where(
            and_(
                DeliveryOrder.customer_id == customer_id,
                DeliveryOrder.status != "cancelled",
                DeliveryOrder.order_date >= start_date,
                DeliveryOrder.order_date <= end_date,
            )
        )
        .order_by(DeliveryOrder.order_date)
    )
    delivery_orders = result.scalars().all()

    # 计算本期发生
    current_debit = sum(order.total_amount for order in delivery_orders)

    # 获取期间内的收款（从已结清的对账单）
    result = await db.execute(
        select(func.sum(Statement.received_amount)).where(
            and_(
                Statement.customer_id == customer_id,
                Statement.settled_at >= start_date,
                Statement.settled_at <= end_date,
                Statement.status == "settled",
            )
        )
    )
    current_credit = result.scalar() or Decimal("0")

    # 计算期末欠款
    closing_balance = opening_balance + current_debit - current_credit

    return {
        "customer_id": customer_id,
        "customer_name": customer.name,
        "period_start": start_date,
        "period_end": end_date,
        "opening_balance": opening_balance,
        "current_period": {
            "debit": current_debit,  # 本期增加（送货）
            "credit": current_credit,  # 本期减少（收款）
            "details": [
                {
                    "date": order.order_date,
                    "type": "delivery",
                    "description": f"送货单 {order.order_no}",
                    "amount": float(order.total_amount),
                }
                for order in delivery_orders
            ],
        },
        "closing_balance": closing_balance,
    }


@router.get("/{customer_id}/items")
async def get_customer_ledger_items(
    customer_id: int,
    start_date: Optional[date] = Query(None, description="开始日期"),
    end_date: Optional[date] = Query(None, description="结束日期"),
    db: AsyncSession = Depends(get_db),
):
    """
    获取客户对账单明细（送货单明细）

    返回指定客户的所有送货单明细，用于对账
    """
    # 验证客户存在
    customer = await db.scalar(select(Customer).where(Customer.id == customer_id))
    if not customer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=f"客户ID {customer_id} 不存在"
        )

    # 构建查询条件
    conditions = [
        DeliveryOrder.customer_id == customer_id,
        DeliveryOrder.status != "cancelled",
    ]

    if start_date:
        conditions.append(DeliveryOrder.order_date >= start_date)
    if end_date:
        conditions.append(DeliveryOrder.order_date <= end_date)

    # 获取送货单及其明细
    result = await db.execute(
        select(DeliveryOrder)
        .where(and_(*conditions))
        .order_by(DeliveryOrder.order_date)
    )
    delivery_orders = result.scalars().all()

    # 构建明细列表
    items = []
    for order in delivery_orders:
        # 获取送货单明细
        result = await db.execute(
            select(DeliveryOrderItem, Product)
            .join(Product, DeliveryOrderItem.product_id == Product.id)
            .where(DeliveryOrderItem.delivery_order_id == order.id)
        )
        order_items = result.all()

        for item, product in order_items:
            items.append(
                {
                    "delivery_order_id": order.id,
                    "delivery_no": order.order_no,
                    "delivery_date": order.order_date,
                    "product_id": item.product_id,
                    "product_name": product.name,
                    "product_code": product.code,
                    "specification": product.specification,
                    "quantity": float(item.quantity),
                    "unit": product.unit,
                    "unit_price": float(item.unit_price),
                    "amount": float(item.amount),
                }
            )

    return {
        "customer_id": customer_id,
        "customer_name": customer.name,
        "period_start": start_date,
        "period_end": end_date,
        "total_items": len(items),
        "total_amount": sum(item["amount"] for item in items),
        "items": items,
    }


@router.get("/statistics")
async def get_ledger_statistics(db: AsyncSession = Depends(get_db)):
    """
    获取往来账统计

    返回应收账款统计（总应收、已收、未收等）
    """
    # 计算总应收（送货单总金额）
    result = await db.execute(
        select(func.sum(DeliveryOrder.total_amount)).where(
            DeliveryOrder.status != "cancelled"
        )
    )
    total_receivable = result.scalar() or Decimal("0")

    # 计算已收款（对账单已收金额）
    result = await db.execute(
        select(func.sum(Statement.received_amount)).where(Statement.status == "settled")
    )
    total_received = result.scalar() or Decimal("0")

    # 计算未收金额
    total_outstanding = total_receivable - total_received

    # 按状态统计对账单
    result = await db.execute(
        select(
            Statement.status, func.count(), func.sum(Statement.total_receivable)
        ).group_by(Statement.status)
    )
    status_stats = result.all()

    status_breakdown = {
        status: {"count": count, "amount": float(amount or 0)}
        for status, count, amount in status_stats
    }

    # 计算有欠款的客户数
    result = await db.execute(
        select(func.count(func.distinct(Statement.customer_id))).where(
            Statement.closing_balance > 0
        )
    )
    customers_with_debt = result.scalar() or 0

    return {
        "summary": {
            "total_receivable": float(total_receivable),
            "total_received": float(total_received),
            "total_outstanding": float(total_outstanding),
            "collection_rate": (
                float(total_received / total_receivable * 100)
                if total_receivable > 0
                else 0
            ),
        },
        "status_breakdown": status_breakdown,
        "customer_debt_summary": {
            "customers_with_debt": customers_with_debt,
            "average_debt_per_customer": (
                float(total_outstanding / customers_with_debt)
                if customers_with_debt > 0
                else 0
            ),
        },
    }


@router.get("/export")
async def export_ledger(
    format: str = Query("excel", description="导出格式: excel, csv"),
    db: AsyncSession = Depends(get_db),
):
    """
    导出往来账

    导出往来账数据为Excel或CSV格式
    """
    # 获取所有客户的欠款数据
    result = await db.execute(select(Customer).where(Customer.is_active == True))
    customers = result.scalars().all()

    export_data = []

    for customer in customers:
        # 计算期末欠款
        result = await db.execute(
            select(func.sum(Statement.closing_balance)).where(
                and_(
                    Statement.customer_id == customer.id,
                    Statement.status != "cancelled",
                )
            )
        )
        closing_balance = result.scalar() or Decimal("0")

        if closing_balance != 0:
            # 计算本期送货金额
            result = await db.execute(
                select(func.sum(DeliveryOrder.total_amount)).where(
                    and_(
                        DeliveryOrder.customer_id == customer.id,
                        DeliveryOrder.status != "cancelled",
                    )
                )
            )
            current_amount = result.scalar() or Decimal("0")

            export_data.append(
                {
                    "客户编码": customer.code or "",
                    "客户名称": customer.name,
                    "联系人": customer.contact_person or "",
                    "联系电话": customer.phone or "",
                    "地址": customer.address or "",
                    "期初欠款": float(0),  # 简化处理
                    "本期送货": float(current_amount),
                    "期末欠款": float(closing_balance),
                }
            )

    # TODO: 实现实际的Excel/CSV导出逻辑
    # 这里返回模拟数据
    return {
        "message": "往来账导出功能",
        "format": format,
        "record_count": len(export_data),
        "data": export_data[:10],  # 只返回前10条作为示例
    }


@router.get("/overdue")
async def get_overdue_ledger(
    days: int = Query(30, description="逾期天数阈值"),
    db: AsyncSession = Depends(get_db),
):
    """
    获取逾期账款

    获取逾期未付的账款（根据账期计算）
    """
    # 获取所有已发送但未结清的对账单
    result = await db.execute(
        select(Statement, Customer)
        .join(Customer, Statement.customer_id == Customer.id)
        .where(and_(Statement.status == "sent", Statement.sent_at is not None))
        .order_by(Statement.sent_at)
    )
    statements = result.all()

    overdue_items = []

    for statement, customer in statements:
        # 计算逾期天数
        if statement.sent_at:
            days_overdue = (datetime.now() - statement.sent_at).days

            if days_overdue >= days:
                overdue_items.append(
                    {
                        "statement_id": statement.id,
                        "statement_no": statement.statement_no,
                        "customer_id": customer.id,
                        "customer_name": customer.name,
                        "customer_phone": customer.phone,
                        "amount_due": float(statement.total_receivable),
                        "amount_paid": float(statement.received_amount),
                        "amount_outstanding": float(statement.closing_balance),
                        "sent_at": (
                            statement.sent_at.isoformat() if statement.sent_at else None
                        ),
                        "days_overdue": days_overdue,
                    }
                )

    return {
        "total_overdue_amount": sum(
            item["amount_outstanding"] for item in overdue_items
        ),
        "total_overdue_invoices": len(overdue_items),
        "overdue_items": overdue_items,
    }
