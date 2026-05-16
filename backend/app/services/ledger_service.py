# -*- coding: utf-8 -*-
"""
往来账服务模块
处理客户往来账相关的业务逻辑
"""

from datetime import datetime, timedelta
from decimal import Decimal
from typing import Any, Dict, List, Optional

from sqlalchemy import and_, func, or_, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import Customer, DeliveryOrder, Statement


class LedgerService:
    """往来账服务类"""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_customer_ledger_summary(
        self, customer_id: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """获取客户往来账汇总"""
        # 基础查询：获取所有客户及其对账单统计
        query = (
            select(
                Customer.id,
                Customer.name,
                Customer.code,
                Customer.contact_person,
                Customer.phone,
                func.coalesce(func.sum(Statement.total_amount), 0).label(
                    "total_receivable"
                ),
                func.count(Statement.id).label("statement_count"),
                func.max(Statement.period_end).label("last_statement_date"),
            )
            .join(
                Statement,
                and_(
                    Statement.customer_id == Customer.id,
                    Statement.status == "confirmed",
                ),
                isouter=True,
            )
            .group_by(
                Customer.id,
                Customer.name,
                Customer.code,
                Customer.contact_person,
                Customer.phone,
            )
        )

        if customer_id:
            query = query.where(Customer.id == customer_id)

        result = await self.db.execute(query)
        customers_data = result.all()

        # 构建返回数据
        ledger_summary = []
        for row in customers_data:
            # 获取该客户的最新送货单日期
            last_delivery_result = await self.db.execute(
                select(func.max(DeliveryOrder.order_date))
                .where(DeliveryOrder.customer_id == row.id)
                .where(DeliveryOrder.status == "delivered")
            )
            last_delivery_date = last_delivery_result.scalar_one_or_none()

            ledger_summary.append(
                {
                    "customer_id": row.id,
                    "customer_name": row.name,
                    "customer_code": row.code,
                    "contact_person": row.contact_person,
                    "phone": row.phone,
                    "total_receivable": float(row.total_receivable or 0),
                    "statement_count": row.statement_count or 0,
                    "last_statement_date": (
                        row.last_statement_date.isoformat()
                        if row.last_statement_date
                        else None
                    ),
                    "last_delivery_date": (
                        last_delivery_date.isoformat() if last_delivery_date else None
                    ),
                    "has_outstanding": float(row.total_receivable or 0) > 0,
                }
            )

        # 按欠款金额排序
        ledger_summary.sort(key=lambda x: x["total_receivable"], reverse=True)

        return ledger_summary

    async def get_customer_ledger_detail(
        self,
        customer_id: int,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> Dict[str, Any]:
        """获取客户往来账明细"""
        # 验证客户是否存在
        customer = await self.db.scalar(
            select(Customer).where(Customer.id == customer_id)
        )
        if not customer:
            raise ValueError(f"客户ID {customer_id} 不存在")

        # 构建查询条件
        conditions = [DeliveryOrder.customer_id == customer_id]
        if start_date:
            conditions.append(DeliveryOrder.order_date >= start_date)
        if end_date:
            conditions.append(DeliveryOrder.order_date <= end_date)

        # 获取送货单明细
        delivery_query = (
            select(DeliveryOrder)
            .where(and_(*conditions))
            .order_by(DeliveryOrder.order_date.desc())
        )
        delivery_result = await self.db.execute(delivery_query)
        delivery_orders = delivery_result.scalars().all()

        # 获取对账单
        statement_conditions = [Statement.customer_id == customer_id]
        if start_date:
            statement_conditions.append(Statement.period_start >= start_date)
        if end_date:
            statement_conditions.append(Statement.period_end <= end_date)

        statement_query = (
            select(Statement)
            .where(and_(*statement_conditions))
            .order_by(Statement.period_start.desc())
        )
        statement_result = await self.db.execute(statement_query)
        statements = statement_result.scalars().all()

        # 计算期初余额（所有已确认对账单的总金额）
        opening_balance_result = await self.db.execute(
            select(func.coalesce(func.sum(Statement.total_amount), 0)).where(
                and_(
                    Statement.customer_id == customer_id,
                    Statement.status == "confirmed",
                    Statement.period_end < start_date,
                )
            )
        )
        opening_balance = float(opening_balance_result.scalar_one_or_none() or 0)

        # 计算本期发生额
        current_period_deliveries = sum(order.total_amount for order in delivery_orders)
        current_period_statements = sum(
            stmt.total_amount for stmt in statements if stmt.status == "confirmed"
        )

        # 计算期末余额
        closing_balance = (
            opening_balance + current_period_deliveries - current_period_statements
        )

        # 构建明细记录
        ledger_entries = []

        # 添加期初余额记录
        if start_date:
            ledger_entries.append(
                {
                    "date": start_date.date(),
                    "type": "期初余额",
                    "document_no": "",
                    "description": f"期初应收款余额",
                    "debit_amount": opening_balance,
                    "credit_amount": 0,
                    "balance": opening_balance,
                }
            )

        # 添加送货单记录
        for order in delivery_orders:
            running_balance = opening_balance
            ledger_entries.append(
                {
                    "date": order.order_date.date(),
                    "type": "送货单",
                    "document_no": order.order_no,
                    "description": f"送货单 - {order.remark or ''}",
                    "debit_amount": float(order.total_amount),
                    "credit_amount": 0,
                    "balance": running_balance + float(order.total_amount),
                }
            )
            opening_balance += float(order.total_amount)

        # 添加对账单记录
        for statement in statements:
            if statement.status == "confirmed":
                running_balance = opening_balance
                ledger_entries.append(
                    {
                        "date": statement.period_end.date(),
                        "type": "对账单",
                        "document_no": statement.statement_no,
                        "description": f"对账单 - {statement.remark or ''}",
                        "debit_amount": 0,
                        "credit_amount": float(statement.total_amount),
                        "balance": running_balance - float(statement.total_amount),
                    }
                )
                opening_balance -= float(statement.total_amount)

        return {
            "customer_id": customer_id,
            "customer_name": customer.name,
            "customer_code": customer.code,
            "period_start": start_date.date() if start_date else None,
            "period_end": end_date.date() if end_date else None,
            "opening_balance": opening_balance
            - current_period_deliveries
            + current_period_statements,
            "current_period_deliveries": float(current_period_deliveries),
            "current_period_statements": float(current_period_statements),
            "closing_balance": closing_balance,
            "ledger_entries": ledger_entries,
        }

    async def get_aging_analysis(
        self, customer_id: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """获取账龄分析"""
        today = datetime.now().date()

        # 获取客户往来账汇总
        ledger_summary = await self.get_customer_ledger_summary(customer_id)

        aging_analysis = []

        for customer_data in ledger_summary:
            if customer_data["total_receivable"] > 0:
                # 获取该客户的所有未结算对账单
                overdue_statements = await self.db.execute(
                    select(
                        Statement.statement_no,
                        Statement.period_end,
                        Statement.total_amount,
                        Statement.status,
                    )
                    .where(
                        and_(
                            Statement.customer_id == customer_data["customer_id"],
                            Statement.status == "confirmed",
                        )
                    )
                    .order_by(Statement.period_end.desc())
                )
                statements = overdue_statements.all()

                # 计算账龄
                current_amount = 0
                overdue_30_days = 0
                overdue_60_days = 0
                overdue_90_days = 0
                overdue_180_days = 0
                overdue_over_180_days = 0

                for stmt in statements:
                    days_overdue = (today - stmt.period_end.date()).days
                    amount = float(stmt.total_amount)

                    if days_overdue <= 0:
                        current_amount += amount
                    elif days_overdue <= 30:
                        overdue_30_days += amount
                    elif days_overdue <= 60:
                        overdue_60_days += amount
                    elif days_overdue <= 90:
                        overdue_90_days += amount
                    elif days_overdue <= 180:
                        overdue_180_days += amount
                    else:
                        overdue_over_180_days += amount

                aging_analysis.append(
                    {
                        "customer_id": customer_data["customer_id"],
                        "customer_name": customer_data["customer_name"],
                        "customer_code": customer_data["customer_code"],
                        "total_receivable": customer_data["total_receivable"],
                        "current_amount": current_amount,
                        "overdue_30_days": overdue_30_days,
                        "overdue_60_days": overdue_60_days,
                        "overdue_90_days": overdue_90_days,
                        "overdue_180_days": overdue_180_days,
                        "overdue_over_180_days": overdue_over_180_days,
                        "total_overdue": overdue_30_days
                        + overdue_60_days
                        + overdue_90_days
                        + overdue_180_days
                        + overdue_over_180_days,
                        "overdue_percentage": (
                            (
                                (
                                    overdue_30_days
                                    + overdue_60_days
                                    + overdue_90_days
                                    + overdue_180_days
                                    + overdue_over_180_days
                                )
                                / customer_data["total_receivable"]
                                * 100
                            )
                            if customer_data["total_receivable"] > 0
                            else 0
                        ),
                    }
                )

        # 按总欠款金额排序
        aging_analysis.sort(key=lambda x: x["total_receivable"], reverse=True)

        return aging_analysis

    async def get_collection_forecast(self, days_ahead: int = 30) -> Dict[str, Any]:
        """获取收款预测"""
        end_date = datetime.now().date() + timedelta(days=days_ahead)

        # 获取即将到期的对账单
        upcoming_statements = await self.db.execute(
            select(
                Customer.name,
                Statement.statement_no,
                Statement.period_end,
                Statement.total_amount,
                Statement.status,
            )
            .join(Customer, Customer.id == Statement.customer_id)
            .where(
                and_(
                    Statement.period_end <= end_date,
                    Statement.period_end >= datetime.now().date(),
                    Statement.status == "confirmed",
                )
            )
            .order_by(Statement.period_end.asc())
        )

        statements = upcoming_statements.all()

        # 按时间段分组
        forecast_data = {"next_7_days": [], "next_15_days": [], "next_30_days": []}

        total_forecast = 0

        for stmt in statements:
            days_until_due = (stmt.period_end - datetime.now().date()).days
            amount = float(stmt.total_amount)
            total_forecast += amount

            forecast_item = {
                "customer_name": stmt.name,
                "statement_no": stmt.statement_no,
                "due_date": stmt.period_end.isoformat(),
                "amount": amount,
                "days_until_due": days_until_due,
            }

            if days_until_due <= 7:
                forecast_data["next_7_days"].append(forecast_item)
            elif days_until_due <= 15:
                forecast_data["next_15_days"].append(forecast_item)
            else:
                forecast_data["next_30_days"].append(forecast_item)

        return {
            "forecast_period": f"未来 {days_ahead} 天",
            "forecast_data": forecast_data,
            "total_forecast": total_forecast,
            "forecast_by_period": {
                "next_7_days": sum(
                    item["amount"] for item in forecast_data["next_7_days"]
                ),
                "next_15_days": sum(
                    item["amount"] for item in forecast_data["next_15_days"]
                ),
                "next_30_days": sum(
                    item["amount"] for item in forecast_data["next_30_days"]
                ),
            },
        }

    async def get_top_debtors(self, limit: int = 10) -> List[Dict[str, Any]]:
        """获取欠款最多的客户"""
        ledger_summary = await self.get_customer_ledger_summary()

        # 过滤有欠款的客户并排序
        debtors = [
            customer for customer in ledger_summary if customer["total_receivable"] > 0
        ]
        debtors.sort(key=lambda x: x["total_receivable"], reverse=True)

        return debtors[:limit]

    async def export_ledger_data(
        self,
        customer_id: Optional[int] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> Dict[str, Any]:
        """导出来往账数据"""
        # 获取往来账汇总
        ledger_summary = await self.get_customer_ledger_summary(customer_id)

        # 获取账龄分析
        aging_analysis = await self.get_aging_analysis(customer_id)

        # 获取客户明细（如果指定了具体客户）
        customer_detail = None
        if customer_id:
            customer_detail = await self.get_customer_ledger_detail(
                customer_id, start_date, end_date
            )

        return {
            "export_date": datetime.now().isoformat(),
            "period": {
                "start_date": start_date.isoformat() if start_date else None,
                "end_date": end_date.isoformat() if end_date else None,
            },
            "ledger_summary": ledger_summary,
            "aging_analysis": aging_analysis,
            "customer_detail": customer_detail,
            "total_customers": len(ledger_summary),
            "total_receivable": sum(
                customer["total_receivable"] for customer in ledger_summary
            ),
            "customers_with_debt": len(
                [c for c in ledger_summary if c["total_receivable"] > 0]
            ),
        }


# 创建服务工厂函数
async def get_ledger_service(db: AsyncSession) -> LedgerService:
    """获取往来账服务实例"""
    return LedgerService(db)
