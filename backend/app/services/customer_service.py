# -*- coding: utf-8 -*-
"""
客户服务模块
处理客户相关的业务逻辑
"""

from typing import Any, Dict, List, Optional

from sqlalchemy import and_, func, or_, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import Customer, DeliveryOrder, Statement
from app.schemas.customer import CustomerCreate, CustomerUpdate


class CustomerService:
    """客户服务类"""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_customer_by_id(self, customer_id: int) -> Optional[Customer]:
        """根据ID获取客户"""
        result = await self.db.execute(
            select(Customer).where(Customer.id == customer_id)
        )
        return result.scalar_one_or_none()

    async def get_customer_by_code(self, code: str) -> Optional[Customer]:
        """根据编码获取客户"""
        result = await self.db.execute(select(Customer).where(Customer.code == code))
        return result.scalar_one_or_none()

    async def create_customer(self, customer_data: CustomerCreate) -> Customer:
        """创建客户"""
        # 检查编码是否已存在
        if customer_data.code:
            existing = await self.get_customer_by_code(customer_data.code)
            if existing:
                raise ValueError(f"客户编码 '{customer_data.code}' 已存在")

        customer = Customer(**customer_data.model_dump())
        self.db.add(customer)

        try:
            await self.db.commit()
            await self.db.refresh(customer)
            return customer
        except IntegrityError as e:
            await self.db.rollback()
            raise ValueError(f"创建客户失败: {str(e)}")

    async def update_customer(
        self, customer_id: int, customer_data: CustomerUpdate
    ) -> Customer:
        """更新客户"""
        customer = await self.get_customer_by_id(customer_id)
        if not customer:
            raise ValueError(f"客户ID {customer_id} 不存在")

        # 检查编码冲突
        if customer_data.code and customer_data.code != customer.code:
            existing = await self.get_customer_by_code(customer_data.code)
            if existing:
                raise ValueError(f"客户编码 '{customer_data.code}' 已被其他客户使用")

        # 更新字段
        update_data = customer_data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(customer, field, value)

        try:
            await self.db.commit()
            await self.db.refresh(customer)
            return customer
        except IntegrityError as e:
            await self.db.rollback()
            raise ValueError(f"更新客户失败: {str(e)}")

    async def delete_customer(self, customer_id: int) -> bool:
        """删除客户"""
        customer = await self.get_customer_by_id(customer_id)
        if not customer:
            raise ValueError(f"客户ID {customer_id} 不存在")

        # 检查是否有关联的送货单
        delivery_count = await self.db.scalar(
            select(func.count())
            .select_from(DeliveryOrder)
            .where(DeliveryOrder.customer_id == customer_id)
        )

        if delivery_count and delivery_count > 0:
            raise ValueError(f"客户 '{customer.name}' 有关联的送货单，无法删除")

        # 检查是否有关联的对账单
        statement_count = await self.db.scalar(
            select(func.count())
            .select_from(Statement)
            .where(Statement.customer_id == customer_id)
        )

        if statement_count and statement_count > 0:
            raise ValueError(f"客户 '{customer.name}' 有关联的对账单，无法删除")

        await self.db.delete(customer)
        await self.db.commit()
        return True

    async def list_customers(
        self,
        page: int = 1,
        page_size: int = 20,
        keyword: Optional[str] = None,
        is_active: Optional[bool] = None,
        order_by: str = "created_at desc",
    ) -> Dict[str, Any]:
        """获取客户列表"""
        # 构建查询条件
        conditions = []
        if keyword:
            keyword_filter = or_(
                Customer.name.ilike(f"%{keyword}%"),
                Customer.code.ilike(f"%{keyword}%"),
                Customer.contact_person.ilike(f"%{keyword}%"),
                Customer.phone.ilike(f"%{keyword}%"),
            )
            conditions.append(keyword_filter)

        if is_active is not None:
            conditions.append(Customer.is_active == is_active)

        # 构建查询
        query = select(Customer)
        if conditions:
            query = query.where(and_(*conditions))

        # 统计总数
        count_query = select(func.count()).select_from(Customer)
        if conditions:
            count_query = count_query.where(and_(*conditions))

        total = await self.db.scalar(count_query)

        # 排序和分页
        if order_by:
            if "desc" in order_by.lower():
                field = order_by.replace(" desc", "").replace(" DESC", "")
                query = query.order_by(getattr(Customer, field).desc())
            else:
                field = order_by.replace(" asc", "").replace(" ASC", "")
                query = query.order_by(getattr(Customer, field).asc())

        offset = (page - 1) * page_size
        query = query.offset(offset).limit(page_size)

        result = await self.db.execute(query)
        customers = result.scalars().all()

        pages = (total + page_size - 1) // page_size

        return {
            "data": customers,
            "total": total,
            "page": page,
            "page_size": page_size,
            "pages": pages,
        }

    async def search_customers_simple(
        self, keyword: Optional[str] = None, limit: int = 20
    ) -> List[Customer]:
        """简单搜索客户（用于下拉选择）"""
        query = select(Customer).where(Customer.is_active == True)

        if keyword:
            query = query.where(
                or_(
                    Customer.name.ilike(f"%{keyword}%"),
                    Customer.code.ilike(f"%{keyword}%"),
                )
            )

        query = query.limit(limit).order_by(Customer.name)

        result = await self.db.execute(query)
        return result.scalars().all()

    async def get_customer_statistics(self, customer_id: int) -> Dict[str, Any]:
        """获取客户统计信息"""
        customer = await self.get_customer_by_id(customer_id)
        if not customer:
            raise ValueError(f"客户ID {customer_id} 不存在")

        # 送货单统计
        delivery_stats = await self.db.execute(
            select(
                func.count(DeliveryOrder.id).label("total_orders"),
                func.sum(DeliveryOrder.total_amount).label("total_amount"),
                func.max(DeliveryOrder.order_date).label("last_order_date"),
            ).where(DeliveryOrder.customer_id == customer_id)
        )
        delivery_data = delivery_stats.first()

        # 对账单统计
        statement_stats = await self.db.execute(
            select(
                func.count(Statement.id).label("total_statements"),
                func.sum(Statement.total_amount).label("total_statement_amount"),
            ).where(Statement.customer_id == customer_id)
        )
        statement_data = statement_stats.first()

        return {
            "customer_id": customer_id,
            "customer_name": customer.name,
            "total_orders": delivery_data.total_orders or 0,
            "total_order_amount": float(delivery_data.total_amount or 0),
            "last_order_date": (
                delivery_data.last_order_date.isoformat()
                if delivery_data.last_order_date
                else None
            ),
            "total_statements": statement_data.total_statements or 0,
            "total_statement_amount": float(statement_data.total_statement_amount or 0),
        }

    async def get_customer_ledger_summary(self, customer_id: int) -> Dict[str, Any]:
        """获取客户往来账汇总"""
        customer = await self.get_customer_by_id(customer_id)
        if not customer:
            raise ValueError(f"客户ID {customer_id} 不存在")

        # 计算欠款总额（已确认的对账单金额 - 已付款金额）
        # 这里需要根据实际业务逻辑调整
        ledger_result = await self.db.execute(
            select(
                func.sum(Statement.total_amount).label("total_receivable"),
                func.count(Statement.id).label("statement_count"),
            ).where(
                and_(
                    Statement.customer_id == customer_id,
                    Statement.status == "confirmed",
                )
            )
        )
        ledger_data = ledger_result.first()

        return {
            "customer_id": customer_id,
            "customer_name": customer.name,
            "total_receivable": float(ledger_data.total_receivable or 0),
            "statement_count": ledger_data.statement_count or 0,
        }

    async def bulk_update_status(self, customer_ids: List[int], is_active: bool) -> int:
        """批量更新客户状态"""
        if not customer_ids:
            return 0

        result = await self.db.execute(
            select(Customer).where(Customer.id.in_(customer_ids))
        )
        customers = result.scalars().all()

        updated_count = 0
        for customer in customers:
            customer.is_active = is_active
            updated_count += 1

        await self.db.commit()
        return updated_count


# 创建服务工厂函数
async def get_customer_service(db: AsyncSession) -> CustomerService:
    """获取客户服务实例"""
    return CustomerService(db)
