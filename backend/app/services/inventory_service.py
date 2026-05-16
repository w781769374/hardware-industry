# -*- coding: utf-8 -*-
"""
库存服务模块
处理库存相关的业务逻辑
"""

from datetime import datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional

from sqlalchemy import and_, func, or_, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import DeliveryOrderItem, Inventory, Product
from app.schemas.inventory import InventoryCreate, InventoryUpdate


class InventoryService:
    """库存服务类"""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_inventory_by_id(self, inventory_id: int) -> Optional[Inventory]:
        """根据ID获取库存记录"""
        result = await self.db.execute(
            select(Inventory).where(Inventory.id == inventory_id)
        )
        return result.scalar_one_or_none()

    async def get_inventory_by_product_id(self, product_id: int) -> Optional[Inventory]:
        """根据产品ID获取库存记录"""
        result = await self.db.execute(
            select(Inventory).where(Inventory.product_id == product_id)
        )
        return result.scalar_one_or_none()

    async def create_inventory(self, inventory_data: InventoryCreate) -> Inventory:
        """创建库存记录"""
        # 验证产品是否存在
        product = await self.db.scalar(
            select(Product).where(Product.id == inventory_data.product_id)
        )
        if not product:
            raise ValueError(f"产品ID {inventory_data.product_id} 不存在")

        # 检查是否已有该产品的库存记录
        existing = await self.get_inventory_by_product_id(inventory_data.product_id)
        if existing:
            raise ValueError(f"产品ID {inventory_data.product_id} 已存在库存记录")

        inventory = Inventory(**inventory_data.model_dump())
        inventory.last_updated = datetime.now()
        self.db.add(inventory)

        try:
            await self.db.commit()
            await self.db.refresh(inventory)
            return inventory
        except IntegrityError as e:
            await self.db.rollback()
            raise ValueError(f"创建库存记录失败: {str(e)}")

    async def update_inventory(
        self, inventory_id: int, inventory_data: InventoryUpdate
    ) -> Inventory:
        """更新库存记录"""
        inventory = await self.get_inventory_by_id(inventory_id)
        if not inventory:
            raise ValueError(f"库存记录ID {inventory_id} 不存在")

        # 更新字段
        update_data = inventory_data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(inventory, field, value)

        # 更新最后更新时间
        inventory.last_updated = datetime.now()

        try:
            await self.db.commit()
            await self.db.refresh(inventory)
            return inventory
        except IntegrityError as e:
            await self.db.rollback()
            raise ValueError(f"更新库存记录失败: {str(e)}")

    async def adjust_inventory_quantity(
        self, product_id: int, quantity_change: float, reason: str = "库存调整"
    ) -> Inventory:
        """调整库存数量"""
        inventory = await self.get_inventory_by_product_id(product_id)
        if not inventory:
            raise ValueError(f"产品ID {product_id} 没有库存记录")

        new_quantity = inventory.quantity + Decimal(str(quantity_change))

        if new_quantity < 0:
            raise ValueError(
                f"调整后的库存数量不能为负数，当前库存 {inventory.quantity}，调整数量 {quantity_change}"
            )

        inventory.quantity = new_quantity
        inventory.last_updated = datetime.now()

        try:
            await self.db.commit()
            await self.db.refresh(inventory)
            return inventory
        except IntegrityError as e:
            await self.db.rollback()
            raise ValueError(f"库存调整失败: {str(e)}")

    async def list_inventory(
        self,
        page: int = 1,
        page_size: int = 20,
        product_id: Optional[int] = None,
        low_stock_only: Optional[bool] = None,
        overstock_only: Optional[bool] = None,
        keyword: Optional[str] = None,
        order_by: str = "last_updated desc",
    ) -> Dict[str, Any]:
        """获取库存列表"""
        # 构建查询条件
        conditions = []
        if product_id:
            conditions.append(Inventory.product_id == product_id)

        # 构建查询（关联产品表）
        query = select(Inventory).join(Product)

        if keyword:
            conditions.append(
                or_(
                    Product.name.ilike(f"%{keyword}%"),
                    Product.category.ilike(f"%{keyword}%"),
                    Product.specification.ilike(f"%{keyword}%"),
                )
            )

        if conditions:
            query = query.where(and_(*conditions))

        result = await self.db.execute(query)
        all_inventory = result.scalars().all()

        # 筛选库存预警
        if low_stock_only:
            all_inventory = [inv for inv in all_inventory if inv.is_low_stock]
        elif overstock_only:
            all_inventory = [inv for inv in all_inventory if inv.is_overstock]

        # 统计总数
        total = len(all_inventory)

        # 排序
        if order_by:
            if "desc" in order_by.lower():
                field = order_by.replace(" desc", "").replace(" DESC", "")
                reverse = True
            else:
                field = order_by.replace(" asc", "").replace(" ASC", "")
                reverse = False

            all_inventory.sort(key=lambda x: getattr(x, field), reverse=reverse)

        # 分页
        offset = (page - 1) * page_size
        inventory_list = all_inventory[offset : offset + page_size]

        pages = (total + page_size - 1) // page_size

        return {
            "data": inventory_list,
            "total": total,
            "page": page,
            "page_size": page_size,
            "pages": pages,
        }

    async def get_low_stock_inventory(
        self, page: int = 1, page_size: int = 20
    ) -> Dict[str, Any]:
        """获取低库存预警列表"""
        return await self.list_inventory(
            page=page, page_size=page_size, low_stock_only=True, order_by="quantity asc"
        )

    async def get_overstock_inventory(
        self, page: int = 1, page_size: int = 20
    ) -> Dict[str, Any]:
        """获取超库存预警列表"""
        return await self.list_inventory(
            page=page,
            page_size=page_size,
            overstock_only=True,
            order_by="quantity desc",
        )

    async def get_product_inventory_summary(self, product_id: int) -> Dict[str, Any]:
        """获取产品库存汇总信息"""
        # 验证产品是否存在
        product = await self.db.scalar(select(Product).where(Product.id == product_id))
        if not product:
            raise ValueError(f"产品ID {product_id} 不存在")

        # 获取库存信息
        inventory = await self.get_inventory_by_product_id(product_id)

        # 获取最近出库记录
        recent_outbound = await self.db.execute(
            select(DeliveryOrderItem)
            .where(DeliveryOrderItem.product_id == product_id)
            .order_by(DeliveryOrderItem.created_at.desc())
            .limit(5)
        )
        recent_records = recent_outbound.scalars().all()

        return {
            "product_id": product_id,
            "product_name": product.name,
            "product_specification": product.specification,
            "product_unit": product.unit,
            "inventory": inventory,
            "current_stock": float(inventory.quantity) if inventory else 0,
            "is_low_stock": inventory.is_low_stock if inventory else False,
            "is_overstock": inventory.is_overstock if inventory else False,
            "recent_outbound_records": recent_records,
        }

    async def get_inventory_statistics(self) -> Dict[str, Any]:
        """获取库存统计信息"""
        # 总库存记录数
        total_count = await self.db.scalar(select(func.count()).select_from(Inventory))

        # 低库存数量
        low_stock_count = 0
        overstock_count = 0
        total_stock_value = 0

        # 获取所有库存记录
        result = await self.db.execute(select(Inventory))
        all_inventory = result.scalars().all()

        for inventory in all_inventory:
            if inventory.is_low_stock:
                low_stock_count += 1
            if inventory.is_overstock:
                overstock_count += 1

            # 计算库存价值（如果有采购价）
            if inventory.product and inventory.product.purchase_price:
                total_stock_value += float(
                    inventory.quantity * inventory.product.purchase_price
                )

        return {
            "total_products": total_count,
            "low_stock_products": low_stock_count,
            "overstock_products": overstock_count,
            "normal_stock_products": total_count - low_stock_count - overstock_count,
            "total_stock_value": total_stock_value,
            "low_stock_percentage": (
                (low_stock_count / total_count * 100) if total_count > 0 else 0
            ),
            "overstock_percentage": (
                (overstock_count / total_count * 100) if total_count > 0 else 0
            ),
        }

    async def check_product_availability(
        self, product_id: int, required_quantity: float
    ) -> Dict[str, Any]:
        """检查产品可用性"""
        inventory = await self.get_inventory_by_product_id(product_id)

        if not inventory:
            return {
                "product_id": product_id,
                "available": False,
                "current_stock": 0,
                "required_quantity": required_quantity,
                "shortage": required_quantity,
                "message": "该产品没有库存记录",
            }

        current_stock = float(inventory.quantity)
        available = current_stock >= required_quantity
        shortage = max(0, required_quantity - current_stock)

        return {
            "product_id": product_id,
            "available": available,
            "current_stock": current_stock,
            "required_quantity": required_quantity,
            "shortage": shortage,
            "message": "库存充足" if available else f"库存不足，缺少 {shortage}",
        }

    async def bulk_check_availability(
        self, product_quantities: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """批量检查产品可用性"""
        results = []
        for item in product_quantities:
            product_id = item.get("product_id")
            quantity = item.get("quantity", 0)

            if product_id and quantity > 0:
                result = await self.check_product_availability(product_id, quantity)
                results.append(result)

        return results

    async def delete_inventory(self, inventory_id: int) -> bool:
        """删除库存记录"""
        inventory = await self.get_inventory_by_id(inventory_id)
        if not inventory:
            raise ValueError(f"库存记录ID {inventory_id} 不存在")

        # 检查是否有关联的出库记录
        outbound_count = await self.db.scalar(
            select(func.count())
            .select_from(DeliveryOrderItem)
            .where(DeliveryOrderItem.product_id == inventory.product_id)
        )

        if outbound_count and outbound_count > 0:
            raise ValueError(f"产品有关联的出库记录，不能删除库存记录")

        await self.db.delete(inventory)
        await self.db.commit()
        return True


# 创建服务工厂函数
async def get_inventory_service(db: AsyncSession) -> InventoryService:
    """获取库存服务实例"""
    return InventoryService(db)
