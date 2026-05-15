# -*- coding: utf-8 -*-
"""
送货单管理 API 路由
"""
from typing import Optional, List
from datetime import date, datetime
from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException, status, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_, func
from sqlalchemy.orm import selectinload
import io
from urllib.parse import quote

from app.database import get_db
from app.models.models import DeliveryOrder, DeliveryOrderItem, Product, Customer
from app.schemas.delivery_order import (
    DeliveryOrderCreate, DeliveryOrderUpdate, DeliveryOrderResponse,
    DeliveryOrderWithItems, DeliveryOrderListResponse, DeliveryOrderSearchParams,
    DeliveryOrderSubmitRequest, DeliveryOrderConfirmRequest, DeliveryOrderCancelRequest
)

router = APIRouter()


def _ensure_product_belongs_to_customer(product: Product, customer_id: int) -> None:
    if product.customer_id is not None and product.customer_id != customer_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Product '{product.name}' is not bound to this customer",
        )


async def generate_order_no(db: AsyncSession) -> str:
    """生成送货单号，格式：SH + 年月日 + 4位流水号

    示例：SH202504190001
    """
    from datetime import date
    today = date.today()
    date_prefix = f"SH{today.strftime('%Y%m%d')}"

    # 查询当天最大的流水号
    result = await db.execute(
        select(DeliveryOrder.order_no).where(
            DeliveryOrder.order_no.like(f"{date_prefix}%")
        ).order_by(DeliveryOrder.order_no.desc())
    )
    last_order = result.scalar()

    if last_order:
        # 提取流水号并加1
        try:
            last_seq = int(last_order[-4:])
            new_seq = last_seq + 1
        except ValueError:
            new_seq = 1
    else:
        new_seq = 1

    return f"{date_prefix}{new_seq:04d}"


@router.get("", response_model=DeliveryOrderListResponse)
async def list_delivery_orders(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    customer_id: Optional[int] = Query(None, description="客户ID"),
    status: Optional[str] = Query(None, description="状态: draft/confirmed/cancelled"),
    start_date: Optional[date] = Query(None, description="开始日期"),
    end_date: Optional[date] = Query(None, description="结束日期"),
    keyword: Optional[str] = Query(None, description="搜索关键词"),
    db: AsyncSession = Depends(get_db)
):
    """
    获取送货单列表
    """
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
        keyword_filter = or_(
            DeliveryOrder.order_no.ilike(f"%{keyword}%"),
            DeliveryOrder.customer.has(Customer.name.ilike(f"%{keyword}%"))
        )
        conditions.append(keyword_filter)

    query = select(DeliveryOrder)
    if conditions:
        query = query.where(and_(*conditions))

    count_query = select(func.count()).select_from(DeliveryOrder)
    if conditions:
        count_query = count_query.where(and_(*conditions))

    total = await db.scalar(count_query)

    offset = (page - 1) * page_size
    query = query.offset(offset).limit(page_size)
    query = query.order_by(DeliveryOrder.created_at.desc())

    result = await db.execute(query)
    orders = result.scalars().all()

    pages = (total + page_size - 1) // page_size

    return DeliveryOrderListResponse(
        data=orders,
        total=total,
        page=page,
        page_size=page_size,
        pages=pages
    )


@router.get("/customer/{customer_id}", response_model=DeliveryOrderListResponse)
async def get_customer_delivery_orders_page(
    customer_id: int,
    status_filter: Optional[str] = Query(None, alias="status", description="状态筛选"),
    db: AsyncSession = Depends(get_db)
):
    customer = await db.scalar(select(Customer).where(Customer.id == customer_id))
    if not customer:
        return DeliveryOrderListResponse(data=[], total=0, page=1, page_size=20, pages=0)

    query = select(DeliveryOrder).where(DeliveryOrder.customer_id == customer_id)
    if status_filter:
        query = query.where(DeliveryOrder.status == status_filter)

    result = await db.execute(query.order_by(DeliveryOrder.created_at.desc()))
    orders = result.scalars().all()

    return DeliveryOrderListResponse(
        data=orders,
        total=len(orders),
        page=1,
        page_size=20,
        pages=1 if orders else 0
    )


@router.post("", response_model=DeliveryOrderWithItems, status_code=status.HTTP_201_CREATED)
async def create_delivery_order(
    order_data: DeliveryOrderCreate,
    db: AsyncSession = Depends(get_db)
):
    """
    创建送货单
    """
    # 验证客户是否存在
    customer = await db.scalar(select(Customer).where(Customer.id == order_data.customer_id))
    if not customer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"客户ID {order_data.customer_id} 不存在"
        )

    # 验证所有产品是否存在且未失效
    if order_data.items:
        for item in order_data.items:
            product = await db.scalar(select(Product).where(Product.id == item.product_id))
            if not product:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"产品ID {item.product_id} 不存在"
                )
            if not product.is_active:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"产品 '{product.name}' 已失效，无法选择"
                )
            target_customer_id = order_data.customer_id or order.customer_id
            _ensure_product_belongs_to_customer(product, target_customer_id)
            _ensure_product_belongs_to_customer(product, order_data.customer_id)

    # 生成单号
    order_no = order_data.order_no or await generate_order_no(db)

    # 检查单号是否已存在
    existing = await db.scalar(select(DeliveryOrder).where(DeliveryOrder.order_no == order_no))
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"送货单号 '{order_no}' 已存在"
        )

    # 创建送货单
    order = DeliveryOrder(
        order_no=order_no,
        customer_id=order_data.customer_id,
        order_date=order_data.order_date,
        delivery_date=order_data.delivery_date,
        status=order_data.status or "draft",
        remark=order_data.remark,
        created_by=order_data.created_by
    )
    db.add(order)
    await db.flush()  # 获取order.id

    # 创建明细
    total_amount = 0
    if order_data.items:
        for item_data in order_data.items:
            amount = item_data.quantity * item_data.unit_price
            item = DeliveryOrderItem(
                delivery_order_id=order.id,
                product_id=item_data.product_id,
                quantity=item_data.quantity,
                unit_price=item_data.unit_price,
                amount=amount,
                remark=item_data.remark
            )
            db.add(item)
            total_amount += amount

    order.total_amount = total_amount
    await db.commit()
    await db.refresh(order)

    # 重新查询以加载关联数据
    result = await db.execute(
        select(DeliveryOrder)
        .options(selectinload(DeliveryOrder.items).selectinload(DeliveryOrderItem.product))
        .where(DeliveryOrder.id == order.id)
    )
    order_with_items = result.scalar_one()

    return order_with_items


@router.post("/{order_id}/export-excel")
async def export_delivery_order_excel(
    order_id: int,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(DeliveryOrder)
        .options(
            selectinload(DeliveryOrder.customer),
            selectinload(DeliveryOrder.items).selectinload(DeliveryOrderItem.product)
        )
        .where(DeliveryOrder.id == order_id)
    )
    order = result.scalar_one_or_none()

    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"送货单ID {order_id} 不存在"
        )

    if order.status not in ["delivered", "confirmed", "reconciled"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="送货单送出后才可以导出"
        )

    from app.services.excel_service import ExcelService
    excel_bytes = ExcelService().export_delivery_order_excel(order)
    customer_name = order.customer.name if order.customer else "未知客户"
    filename = f"送货单_{order.order_no}_{customer_name}.xlsx"

    return StreamingResponse(
        io.BytesIO(excel_bytes),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": f"attachment; filename*=UTF-8''{quote(filename)}"
        }
    )


@router.get("/{order_id}", response_model=DeliveryOrderWithItems)
async def get_delivery_order(
    order_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    获取送货单详情（包含明细）
    """
    # 使用 selectinload 预加载 items 关系
    result = await db.execute(
        select(DeliveryOrder)
        .options(
            selectinload(DeliveryOrder.items).selectinload(DeliveryOrderItem.product)
        )
        .where(DeliveryOrder.id == order_id)
    )
    order = result.scalar_one_or_none()

    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"送货单ID {order_id} 不存在"
        )

    # 直接返回 order 对象，让 Pydantic 处理序列化
    return order


@router.put("/{order_id}", response_model=DeliveryOrderWithItems)
async def update_delivery_order(
    order_id: int,
    order_data: DeliveryOrderUpdate,
    db: AsyncSession = Depends(get_db)
):
    """
    更新送货单
    """
    order = await db.scalar(
        select(DeliveryOrder).where(DeliveryOrder.id == order_id)
    )

    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"送货单ID {order_id} 不存在"
        )

    # 只有草稿状态可以修改
    if order.status not in ["draft", "pending", "delivered"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Delivery order cannot be edited after confirmation, current status: {order.status}"
        )

    # 更新字段
    update_data = order_data.model_dump(exclude_unset=True, exclude={"items"})
    for field, value in update_data.items():
        setattr(order, field, value)

    # 更新明细
    if order_data.items:
        # 删除原有明细 - 使用delete语句
        await db.execute(
            DeliveryOrderItem.__table__.delete().where(DeliveryOrderItem.delivery_order_id == order_id)
        )

        # 验证所有产品是否有效
        for item_data in order_data.items:
            product = await db.scalar(select(Product).where(Product.id == item_data.product_id))
            if not product:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"产品ID {item_data.product_id} 不存在"
                )
            if not product.is_active:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"产品 '{product.name}' 已失效，无法选择"
                )

        # 创建新明细
        total_amount = 0
        for item_data in order_data.items:
            amount = item_data.quantity * item_data.unit_price
            item = DeliveryOrderItem(
                delivery_order_id=order_id,
                product_id=item_data.product_id,
                quantity=item_data.quantity,
                unit_price=item_data.unit_price,
                amount=amount,
                remark=item_data.remark
            )
            db.add(item)
            total_amount += amount

        order.total_amount = total_amount

    await db.commit()

    result = await db.execute(
        select(DeliveryOrder)
        .options(selectinload(DeliveryOrder.items).selectinload(DeliveryOrderItem.product))
        .where(DeliveryOrder.id == order.id)
    )
    return result.scalar_one()


@router.delete("/{order_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_delivery_order(
    order_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    删除送货单
    """
    order = await db.scalar(
        select(DeliveryOrder).where(DeliveryOrder.id == order_id)
    )

    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"送货单ID {order_id} 不存在"
        )

    # 只有草稿状态可以删除
    if order.status not in ["draft", "pending"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"只有草稿状态的送货单可以删除，当前状态: {order.status}"
        )

    await db.delete(order)
    await db.commit()

    return None


@router.post("/{order_id}/submit", response_model=DeliveryOrderResponse)
async def submit_delivery_order(
    order_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    兼容旧客户端的提交入口。新流程不再需要审批，提交等同于直接确认。
    """
    order = await db.scalar(
        select(DeliveryOrder).where(DeliveryOrder.id == order_id)
    )

    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"送货单ID {order_id} 不存在"
        )

    if order.status not in ["draft", "pending"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"只有草稿状态的送货单可以确认，当前状态: {order.status}"
        )

    order.status = "delivered"
    order.delivery_date = datetime.combine(date.today(), datetime.min.time())
    await db.commit()
    await db.refresh(order)

    return order


@router.post("/{order_id}/confirm", response_model=DeliveryOrderResponse)
async def confirm_delivery_order(
    order_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    确认送货单（draft -> confirmed）
    确认时自动扣减库存
    """
    from app.models.models import Inventory

    order = await db.scalar(
        select(DeliveryOrder)
        .options(selectinload(DeliveryOrder.items))
        .where(DeliveryOrder.id == order_id)
    )

    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"送货单ID {order_id} 不存在"
        )

    if order.status not in ["draft", "pending", "processing", "delivering", "delivered"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"只有草稿状态的送货单可以确认，当前状态: {order.status}"
        )

    # 扣减库存
    for item in order.items:
        # 查询库存记录
        inventory = await db.scalar(
            select(Inventory).where(Inventory.product_id == item.product_id)
        )

        if not inventory:
            product = await db.scalar(
                select(Product).where(Product.id == item.product_id)
            )
            product_name = product.name if product else f"产品ID {item.product_id}"
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"产品 '{product_name}' 没有库存记录，无法确认出库"
            )

        # 检查库存是否足够
        if inventory.quantity < item.quantity:
            product = await db.scalar(
                select(Product).where(Product.id == item.product_id)
            )
            product_name = product.name if product else f"产品ID {item.product_id}"
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"产品 '{product_name}' 库存不足，当前库存: {inventory.quantity}，需要: {item.quantity}"
            )

        # 扣减库存
        inventory.quantity -= item.quantity
        inventory.last_updated = datetime.now()

    order.status = "confirmed"
    order.delivery_date = datetime.combine(date.today(), datetime.min.time())
    await db.commit()
    await db.refresh(order)

    return order


@router.post("/{order_id}/cancel", response_model=DeliveryOrderResponse)
async def cancel_delivery_order(
    order_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    取消送货单（任何状态 -> cancelled）
    """
    from app.models.models import Inventory

    order = await db.scalar(
        select(DeliveryOrder)
        .options(selectinload(DeliveryOrder.items))
        .where(DeliveryOrder.id == order_id)
    )

    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"送货单ID {order_id} 不存在"
        )

    if order.status == "cancelled":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="送货单已处于取消状态"
        )

    if order.status == "reconciled" or order.statement_id is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="已生成对账单的送货单不能取消"
        )

    if order.status == "confirmed":
        for item in order.items:
            inventory = await db.scalar(
                select(Inventory).where(Inventory.product_id == item.product_id)
            )
            if inventory:
                inventory.quantity += item.quantity
                inventory.last_updated = datetime.now()
            else:
                db.add(
                    Inventory(
                        product_id=item.product_id,
                        quantity=item.quantity,
                        location=None,
                        min_quantity=None,
                        max_quantity=None,
                        last_updated=datetime.now(),
                    )
                )

    order.status = "cancelled"
    await db.commit()
    await db.refresh(order)

    return order


@router.get("/customer/{customer_id}", response_model=List[DeliveryOrderResponse])
async def get_customer_delivery_orders(
    customer_id: int,
    status: Optional[str] = Query(None, description="状态筛选"),
    db: AsyncSession = Depends(get_db)
):
    """
    获取客户的送货单列表
    """
    # 验证客户存在
    customer = await db.scalar(select(Customer).where(Customer.id == customer_id))
    if not customer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"客户ID {customer_id} 不存在"
        )

    query = select(DeliveryOrder).where(DeliveryOrder.customer_id == customer_id)

    if status:
        query = query.where(DeliveryOrder.status == status)

    query = query.order_by(DeliveryOrder.created_at.desc())

    # 预加载 customer 关系以避免懒加载问题
    query = query.options(selectinload(DeliveryOrder.customer))

    result = await db.execute(query)
    orders = result.scalars().all()

    return orders
