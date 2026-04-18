# -*- coding: utf-8 -*-
"""
对账单服务模块
处理对账单相关的业务逻辑
"""
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta
from decimal import Decimal
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_, func, text
from sqlalchemy.exc import IntegrityError

from app.models.models import Statement, DeliveryOrder, Customer
from app.schemas.statement import StatementCreate, StatementUpdate


class StatementService:
    """对账单服务类"""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def generate_statement_no(self) -> str:
        """生成对账单号"""
        # 格式：ST202412150001（ST + 年月日 + 4位流水号）
        today = datetime.now()
        prefix = f"ST{today.strftime('%Y%m%d')}"
        
        # 查询今天的最大单号
        result = await self.db.execute(
            select(Statement.statement_no)
            .where(Statement.statement_no.like(f"{prefix}%"))
            .order_by(Statement.statement_no.desc())
            .limit(1)
        )
        last_statement_no = result.scalar_one_or_none()
        
        if last_statement_no:
            # 提取流水号并加1
            sequence = int(last_statement_no[-4:]) + 1
        else:
            sequence = 1
            
        return f"{prefix}{sequence:04d}"

    async def create_statement(self, statement_data: StatementCreate) -> Statement:
        """创建对账单"""
        # 验证客户是否存在
        customer = await self.db.scalar(
            select(Customer).where(Customer.id == statement_data.customer_id)
        )
        if not customer:
            raise ValueError(f"客户ID {statement_data.customer_id} 不存在")

        # 验证对账期间
        if statement_data.period_end < statement_data.period_start:
            raise ValueError("对账结束日期不能早于开始日期")

        # 检查是否已有相同期间的对账单
        existing = await self.db.scalar(
            select(Statement).where(
                and_(
                    Statement.customer_id == statement_data.customer_id,
                    Statement.period_start == statement_data.period_start,
                    Statement.period_end == statement_data.period_end
                )
            )
        )
        if existing:
            raise ValueError(f"客户在该期间 ({statement_data.period_start.date()} 至 {statement_data.period_end.date()}) 已有对账单")

        # 获取该期间的客户送货单
        delivery_orders = await self._get_customer_delivery_orders_in_period(
            statement_data.customer_id,
            statement_data.period_start,
            statement_data.period_end
        )

        if not delivery_orders:
            raise ValueError("该期间内没有送货单，无法生成对账单")

        # 计算总金额
        total_amount = sum(order.total_amount for order in delivery_orders)

        # 生成单号并创建对账单
        statement_no = await self.generate_statement_no()
        
        statement_dict = statement_data.model_dump()
        statement_dict['statement_no'] = statement_no
        statement_dict['total_amount'] = total_amount
        statement_dict['status'] = 'draft'

        statement = Statement(**statement_dict)
        self.db.add(statement)
        
        try:
            await self.db.commit()
            await self.db.refresh(statement)
            return statement
        except IntegrityError as e:
            await self.db.rollback()
            raise ValueError(f"创建对账单失败: {str(e)}")

    async def _get_customer_delivery_orders_in_period(
        self, 
        customer_id: int, 
        period_start: datetime, 
        period_end: datetime
    ) -> List[DeliveryOrder]:
        """获取客户在指定期间的送货单"""
        result = await self.db.execute(
            select(DeliveryOrder).where(
                and_(
                    DeliveryOrder.customer_id == customer_id,
                    DeliveryOrder.order_date >= period_start,
                    DeliveryOrder.order_date <= period_end,
                    DeliveryOrder.status == 'delivered'  # 只包含已送货的订单
                )
            ).order_by(DeliveryOrder.order_date.desc())
        )
        return result.scalars().all()

    async def get_statement_by_id(self, statement_id: int) -> Optional[Statement]:
        """根据ID获取对账单"""
        result = await self.db.execute(
            select(Statement).where(Statement.id == statement_id)
        )
        return result.scalar_one_or_none()

    async def get_statement_by_no(self, statement_no: str) -> Optional[Statement]:
        """根据单号获取对账单"""
        result = await self.db.execute(
            select(Statement).where(Statement.statement_no == statement_no)
        )
        return result.scalar_one_or_none()

    async def confirm_statement(self, statement_id: int, confirmed_by: str = None) -> Statement:
        """确认对账单"""
        statement = await self.get_statement_by_id(statement_id)
        if not statement:
            raise ValueError(f"对账单ID {statement_id} 不存在")

        if statement.status != 'draft':
            raise ValueError(f"对账单状态为 '{statement.status}'，不能确认")

        statement.status = 'confirmed'
        statement.confirmed_at = datetime.now()
        if confirmed_by:
            statement.confirmed_by = confirmed_by

        await self.db.commit()
        await self.db.refresh(statement)
        return statement

    async def mark_statement_paid(self, statement_id: int, paid_by: str = None) -> Statement:
        """标记对账单为已付款"""
        statement = await self.get_statement_by_id(statement_id)
        if not statement:
            raise ValueError(f"对账单ID {statement_id} 不存在")

        if statement.status != 'confirmed':
            raise ValueError(f"对账单状态为 '{statement.status}'，不能标记为已付款")

        statement.status = 'paid'
        if paid_by:
            statement.confirmed_by = paid_by

        await self.db.commit()
        await self.db.refresh(statement)
        return statement

    async def update_statement(self, statement_id: int, statement_data: StatementUpdate) -> Statement:
        """更新对账单"""
        statement = await self.get_statement_by_id(statement_id)
        if not statement:
            raise ValueError(f"对账单ID {statement_id} 不存在")

        # 已确认的对账单不能修改关键信息
        if statement.status != 'draft':
            # 只允许修改备注等非关键字段
            if any(field in statement_data.model_dump(exclude_unset=True) for field in ['period_start', 'period_end', 'customer_id']):
                raise ValueError(f"对账单状态为 '{statement.status}'，不能修改关键信息")

        # 验证对账期间
        if (hasattr(statement_data, 'period_start') and statement_data.period_start) or \
           (hasattr(statement_data, 'period_end') and statement_data.period_end):
            period_start = statement_data.period_start or statement.period_start
            period_end = statement_data.period_end or statement.period_end
            
            if period_end < period_start:
                raise ValueError("对账结束日期不能早于开始日期")

        # 更新字段
        update_data = statement_data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(statement, field, value)

        try:
            await self.db.commit()
            await self.db.refresh(statement)
            return statement
        except IntegrityError as e:
            await self.db.rollback()
            raise ValueError(f"更新对账单失败: {str(e)}")

    async def delete_statement(self, statement_id: int) -> bool:
        """删除对账单"""
        statement = await self.get_statement_by_id(statement_id)
        if not statement:
            raise ValueError(f"对账单ID {statement_id} 不存在")

        if statement.status != 'draft':
            raise ValueError(f"对账单状态为 '{statement.status}'，不能删除")

        await self.db.delete(statement)
        await self.db.commit()
        return True

    async def list_statements(
        self,
        page: int = 1,
        page_size: int = 20,
        customer_id: Optional[int] = None,
        status: Optional[str] = None,
        period_start: Optional[datetime] = None,
        period_end: Optional[datetime] = None,
        keyword: Optional[str] = None,
        order_by: str = "period_start desc"
    ) -> Dict[str, Any]:
        """获取对账单列表"""
        # 构建查询条件
        conditions = []
        if customer_id:
            conditions.append(Statement.customer_id == customer_id)
        
        if status:
            conditions.append(Statement.status == status)
        
        if period_start:
            conditions.append(Statement.period_start >= period_start)
        
        if period_end:
            conditions.append(Statement.period_end <= period_end)
        
        if keyword:
            conditions.append(Statement.statement_no.ilike(f"%{keyword}%"))

        # 构建查询
        query = select(Statement)
        if conditions:
            query = query.where(and_(*conditions))

        # 统计总数
        count_query = select(func.count()).select_from(Statement)
        if conditions:
            count_query = count_query.where(and_(*conditions))

        total = await self.db.scalar(count_query)

        # 排序和分页
        if order_by:
            if "desc" in order_by.lower():
                field = order_by.replace(" desc", "").replace(" DESC", "")
                query = query.order_by(getattr(Statement, field).desc())
            else:
                field = order_by.replace(" asc", "").replace(" ASC", "")
                query = query.order_by(getattr(Statement, field).asc())

        offset = (page - 1) * page_size
        query = query.offset(offset).limit(page_size)

        result = await self.db.execute(query)
        statements = result.scalars().all()

        pages = (total + page_size - 1) // page_size

        return {
            "data": statements,
            "total": total,
            "page": page,
            "page_size": page_size,
            "pages": pages
        }

    async def get_customer_statements(
        self,
        customer_id: int,
        page: int = 1,
        page_size: int = 20,
        status: Optional[str] = None
    ) -> Dict[str, Any]:
        """获取客户的对账单列表"""
        return await self.list_statements(
            page=page,
            page_size=page_size,
            customer_id=customer_id,
            status=status
        )

    async def get_statement_details(self, statement_id: int) -> Dict[str, Any]:
        """获取对账单详情（包含相关送货单）"""
        statement = await self.get_statement_by_id(statement_id)
        if not statement:
            raise ValueError(f"对账单ID {statement_id} 不存在")

        # 获取对账期间内的送货单
        delivery_orders = await self._get_customer_delivery_orders_in_period(
            statement.customer_id,
            statement.period_start,
            statement.period_end
        )

        return {
            "statement": statement,
            "delivery_orders": delivery_orders,
            "order_count": len(delivery_orders),
            "total_amount": float(statement.total_amount)
        }

    async def get_statement_statistics(
        self,
        period_start: Optional[datetime] = None,
        period_end: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """获取对账单统计信息"""
        conditions = []
        if period_start:
            conditions.append(Statement.period_start >= period_start)
        if period_end:
            conditions.append(Statement.period_end <= period_end)

        # 按状态统计
        status_stats = await self.db.execute(
            select(
                Statement.status,
                func.count(Statement.id).label('count'),
                func.sum(Statement.total_amount).label('total_amount')
            ).where(and_(*conditions) if conditions else True)
            .group_by(Statement.status)
        )
        
        status_data = {}
        for row in status_stats.all():
            status_data[row.status] = {
                "count": row.count,
                "total_amount": float(row.total_amount or 0)
            }

        # 总体统计
        total_stats = await self.db.execute(
            select(
                func.count(Statement.id).label('total_count'),
                func.sum(Statement.total_amount).label('total_amount'),
                func.avg(Statement.total_amount).label('avg_amount')
            ).where(and_(*conditions) if conditions else True)
        )
        
        total_data = total_stats.first()

        return {
            "status_statistics": status_data,
            "total_statements": total_data.total_count or 0,
            "total_amount": float(total_data.total_amount or 0),
            "average_amount": float(total_data.avg_amount or 0)
        }

    async def preview_statement(
        self,
        customer_id: int,
        period_start: datetime,
        period_end: datetime
    ) -> Dict[str, Any]:
        """预览对账单（不实际创建）"""
        # 验证客户是否存在
        customer = await self.db.scalar(
            select(Customer).where(Customer.id == customer_id)
        )
        if not customer:
            raise ValueError(f"客户ID {customer_id} 不存在")

        # 验证对账期间
        if period_end < period_start:
            raise ValueError("对账结束日期不能早于开始日期")

        # 获取该期间的客户送货单
        delivery_orders = await self._get_customer_delivery_orders_in_period(
            customer_id, period_start, period_end
        )

        if not delivery_orders:
            raise ValueError("该期间内没有送货单")

        # 计算总金额
        total_amount = sum(order.total_amount for order in delivery_orders)

        return {
            "customer_id": customer_id,
            "customer_name": customer.name,
            "period_start": period_start,
            "period_end": period_end,
            "delivery_orders": delivery_orders,
            "order_count": len(delivery_orders),
            "total_amount": float(total_amount),
            "preview": True
        }


# 创建服务工厂函数
async def get_statement_service(db: AsyncSession) -> StatementService:
    """获取对账单服务实例"""
    return StatementService(db)