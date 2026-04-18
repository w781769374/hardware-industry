# -*- coding: utf-8 -*-
"""
送货单服务模块
处理送货单相关的业务逻辑
"""
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_, func, text
from sqlalchemy.exc import IntegrityError

from app.models.models import (
    DeliveryOrder, DeliveryOrderItem, Customer, Product, Inventory
)
from app.schemas.delivery_order import (
    DeliveryOrderCreate, DeliveryOrderUpdate, DeliveryOrderItemCreate
)


class DeliveryOrderService:
    """送货单服务类"""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def generate_order_no(self) -> str:
        """生成送货单号"""
        # 格式：SD202412150001（SD + 年月日 + 4位流水号）
        today = datetime.now()
        prefix = f"SD{today.strftime('%Y%m%d')}"
        
        # 查询今天的最大单号
        result = await self.db.execute(
            select(DeliveryOrder.order_no)
            .where(DeliveryOrder.order_no.like(f"{prefix}%"))
            .order_by(DeliveryOrder.order_no.desc())
            .limit(1)
        )
        last_order_no = result.scalar_one_or_none()
        
        if last_order_no:
            # 提取流水号并加1
            sequence = int(last_order_no[-4:]) + 1
        else:
            sequence = 1
            
        return f"{prefix}{sequence:04d}"

    async def create_delivery_order(self, order_data: DeliveryOrderCreate) -> DeliveryOrder:
        """创建送货单"""
        # 验证客户是否存在
        customer = await self.db.scalar(
            select(Customer).where(Customer.id == order_data.customer_id)
        )
        if not customer:
            raise ValueError(f"客户ID {order_data.customer_id} 不存在")

        # 生成单号
        order_no = await self.generate_order_no()
        
        # 创建送货单
        order_dict = order_data.model_dump(exclude={'items'})
        order_dict['order_no'] = order_no
        order_dict['status'] = 'pending'
        
        delivery_order = DeliveryOrder(**order_dict)
        self.db.add(delivery_order)
        
        # 添加明细项
        total_amount = 0
        for item_data in order_data.items:
            item = await self._create_delivery_item(delivery_order.id, item_data)
            delivery_order.items.append(item)
            total_amount += item.amount
        
        # 更新总金额
        delivery_order.total_amount = total_amount
        
        try:
            await self.db.commit()
            await self.db.refresh(delivery_order)
            return delivery_order
        except IntegrityError as e:
            await self.db.rollback()
            raise ValueError(f"创建送货单失败: {str(e)}")

    async def _create_delivery_item(self, delivery_order_id: int, item_data: DeliveryOrderItemCreate) -> DeliveryOrderItem:
        """创建送货单明细项"""
        # 验证产品是否存在
        product = await self.db.scalar(
            select(Product).where(Product.id == item_data.product_id)
        )
        if not product:
            raise ValueError(f"产品ID {item_data.product_id} 不存在")

        # 验证库存是否充足
        inventory = await self.db.scalar(
            select(Inventory).where(Inventory.product_id == item_data.product_id)
        )
        
        if inventory and inventory.quantity < item_data.quantity:
            raise ValueError(f"产品 '{product.name}' 库存不足，当前库存 {inventory.quantity}，需要 {item_data.quantity}")

        item_dict = item_data.model_dump()
        item_dict['delivery_order_id'] = delivery_order_id
        
        delivery_item = DeliveryOrderItem(**item_dict)
        return delivery_item

    async def get_delivery_order_by_id(self, order_id: int) -> Optional[DeliveryOrder]:
        """根据ID获取送货单"""
        result = await self.db.execute(
            select(DeliveryOrder)
            .where(DeliveryOrder.id == order_id)
        )
        return result.scalar_one_or_none()

    async def get_delivery_order_by_no(self, order_no: str) -> Optional[DeliveryOrder]:
        """根据单号获取送货单"""
        result = await self.db.execute(
            select(DeliveryOrder)
            .where(DeliveryOrder.order_no == order_no)
        )
        return result.scalar_one_or_none()

    async def update_delivery_order(self, order_id: int, order_data: DeliveryOrderUpdate) -> DeliveryOrder:
        """更新送货单"""
        order = await self.get_delivery_order_by_id(order_id)
        if not order:
            raise ValueError(f"送货单ID {order_id} 不存在")

        # 检查状态，已确认的送货单不能修改
        if order.status in ['delivered', 'cancelled']:
            raise ValueError(f"送货单状态为 '{order.status}'，不能修改")

        # 更新基本信息
        update_data = order_data.model_dump(exclude_unset=True, exclude={'items'})
        for field, value in update_data.items():
            setattr(order, field, value)

        # 如果更新了明细项
        if hasattr(order_data, 'items') and order_data.items is not None:
            # 删除原有明细项
            await self.db.execute(
                text("DELETE FROM delivery_order_items WHERE delivery_order_id = :order_id"),
                {"order_id": order_id}
            )
            
            # 添加新明细项
            total_amount = 0
            for item_data in order_data.items:
                item = await self._create_delivery_item(order_id, item_data)
                self.db.add(item)
                total_amount += item.amount
            
            # 更新总金额
            order.total_amount = total_amount

        try:
            await self.db.commit()
            await self.db.refresh(order)
            return order
        except IntegrityError as e:
            await self.db.rollback()
            raise ValueError(f"更新送货单失败: {str(e)}")

    async def delete_delivery_order(self, order_id: int) -> bool:
        """删除送货单"""
        order = await self.get_delivery_order_by_id(order_id)
        if not order:
            raise ValueError(f"送货单ID {order_id} 不存在")

        # 检查状态，已确认的送货单不能删除
        if order.status in ['delivered']:
            raise ValueError(f"送货单状态为 '{order.status}'，不能删除")

        await self.db.delete(order)
        await self.db.commit()
        return True

    async def submit_delivery_order(self, order_id: int, submitted_by: str = None) -> DeliveryOrder:
        """提交送货单"""
        order = await self.get_delivery_order_by_id(order_id)
        if not order:
            raise ValueError(f"送货单ID {order_id} 不存在")

        if order.status != 'pending':
            raise ValueError(f"送货单状态为 '{order.status}'，不能提交")

        if not order.items:
            raise ValueError("送货单没有明细项，不能提交")

        order.status = 'processing'
        if submitted_by:
            order.created_by = submitted_by

        # 扣减库存
        for item in order.items:
            await self._deduct_inventory(item.product_id, item.quantity)

        await self.db.commit()
        await self.db.refresh(order)
        return order

    async def confirm_delivery_order(self, order_id: int, confirmed_by: str = None) -> DeliveryOrder:
        """确认送货单"""
        order = await self.get_delivery_order_by_id(order_id)
        if not order:
            raise ValueError(f"送货单ID {order_id} 不存在")

        if order.status != 'processing':
            raise ValueError(f"送货单状态为 '{order.status}'，不能确认")

        order.status = 'delivered'
        order.delivery_date = datetime.now()
        if confirmed_by:
            order.created_by = confirmed_by

        await self.db.commit()
        await self.db.refresh(order)
        return order

    async def cancel_delivery_order(self, order_id: int, cancelled_by: str = None) -> DeliveryOrder:
        """取消送货单"""
        order = await self.get_delivery_order_by_id(order_id)
        if not order:
            raise ValueError(f"送货单ID {order_id} 不存在")

        if order.status == 'delivered':
            raise ValueError("已送货的送货单不能取消")

        # 如果之前扣减了库存，需要恢复
        if order.status == 'processing':
            for item in order.items:
                await self._restore_inventory(item.product_id, item.quantity)

        order.status = 'cancelled'
        if cancelled_by:
            order.created_by = cancelled_by

        await self.db.commit()
        await self.db.refresh(order)
        return order

    async def _deduct_inventory(self, product_id: int, quantity: float) -> None:
        """扣减库存"""
        inventory = await self.db.scalar(
            select(Inventory).where(Inventory.product_id == product_id)
        )
        
        if inventory:
            inventory.quantity -= quantity
            inventory.last_updated = datetime.now()

    async def _restore_inventory(self, product_id: int, quantity: float) -> None:
        """恢复库存"""
        inventory = await self.db.scalar(
            select(Inventory).where(Inventory.product_id == product_id)
        )
        
        if inventory:
            inventory.quantity += quantity
            inventory.last_updated = datetime.now()

    async def list_delivery_orders(
        self,
        page: int = 1,
        page_size: int = 20,
        customer_id: Optional[int] = None,
        status: Optional[str] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        keyword: Optional[str] = None,
        order_by: str = "order_date desc"
    ) -> Dict[str, Any]:
        """获取送货单列表"""
        # 构建查询条件
        conditions = []
        if customer_id:
            conditions.append(DeliveryOrder.customer_id == customer_id)
        
        if status:
            conditions.append(DeliveryOrder.status == status)
        
        if start_date:
            conditions.append(DeliveryOrder.order_date >= start_date)
        
        if end_date:
            conditions.append(DeliveryOrder.order_date <= end_date)
        
        if keyword:
            conditions.append(DeliveryOrder.order_no.ilike(f"%{keyword}%"))

        # 构建查询
        query = select(DeliveryOrder)
        if conditions:
            query = query.where(and_(*conditions))

        # 统计总数
        count_query = select(func.count()).select_from(DeliveryOrder)
        if conditions:
            count_query = count_query.where(and_(*conditions))

        total = await self.db.scalar(count_query)

        # 排序和分页
        if order_by:
            if "desc" in order_by.lower():
                field = order_by.replace(" desc", "").replace(" DESC", "")
                query = query.order_by(getattr(DeliveryOrder, field).desc())
            else:
                field = order_by.replace(" asc", "").replace(" ASC", "")
                query = query.order_by(getattr(DeliveryOrder, field).asc())

        offset = (page - 1) * page_size
        query = query.offset(offset).limit(page_size)

        result = await self.db.execute(query)
        orders = result.scalars().all()

        pages = (total + page_size - 1) // page_size

        return {
            "data": orders,
            "total": total,
            "page": page,
            "page_size": page_size,
            "pages": pages
        }

    async def get_customer_delivery_orders(
        self,
        customer_id: int,
        page: int = 1,
        page_size: int = 20,
        status: Optional[str] = None
    ) -> Dict[str, Any]:
        """获取客户的送货单列表"""
        return await self.list_delivery_orders(
            page=page,
            page_size=page_size,
            customer_id=customer_id,
            status=status
        )

    async def get_delivery_order_statistics(self, start_date: Optional[datetime] = None, 
                                          end_date: Optional[datetime] = None) -> Dict[str, Any]:
        """获取送货单统计信息"""
        conditions = []
        if start_date:
            conditions.append(DeliveryOrder.order_date >= start_date)
        if end_date:
            conditions.append(DeliveryOrder.order_date <= end_date)

        # 按状态统计
        status_stats = await self.db.execute(
            select(
                DeliveryOrder.status,
                func.count(DeliveryOrder.id).label('count'),
                func.sum(DeliveryOrder.total_amount).label('total_amount')
            ).where(and_(*conditions) if conditions else True)
            .group_by(DeliveryOrder.status)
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
                func.count(DeliveryOrder.id).label('total_count'),
                func.sum(DeliveryOrder.total_amount).label('total_amount'),
                func.avg(DeliveryOrder.total_amount).label('avg_amount')
            ).where(and_(*conditions) if conditions else True)
        )
        
        total_data = total_stats.first()

        return {
            "status_statistics": status_data,
            "total_orders": total_data.total_count or 0,
            "total_amount": float(total_data.total_amount or 0),
            "average_amount": float(total_data.avg_amount or 0)
        }


# 创建服务工厂函数
async def get_delivery_order_service(db: AsyncSession) -> DeliveryOrderService:
    """获取送货单服务实例"""
    return DeliveryOrderService(db)