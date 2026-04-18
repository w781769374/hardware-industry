# -*- coding: utf-8 -*-
"""
送货单管理 API 路由
"""
from typing import Optional, List
from datetime import date, datetime
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_, func
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.models.models import DeliveryOrder, DeliveryOrderItem, Product, Customer
from app.schemas.delivery_order import (
    DeliveryOrderCreate, DeliveryOrderUpdate, DeliveryOrderResponse,
    DeliveryOrderWithItems, DeliveryOrderListResponse, DeliveryOrderSearchParams,
    DeliveryOrderSubmitRequest, DeliveryOrderConfirmRequest, DeliveryOrderCancelRequest
)

router = APIRouter()


def generate_order_no():
    """生成送货单号"""
    return f"DO{datetime.now().strftime('%Y%m%d%H%M%S')}"


@router.get("", response_model=DeliveryOrderListResponse)
async def list_delivery_orders(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    customer_id: Optional[int] = Query(None, description="客户ID"),
    status: Optional[str] = Query(None, description="状态: draft/submitted/confirmed/cancelled"),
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

    # 验证所有产品是否存在
    if order_data.items:
        for item in order_data.items:
            product = await db.scalar(select(Product).where(Product.id == item.product_id))
            if not product:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"产品ID {item.product_id} 不存在"
                )

    # 生成单号
    order_no = order_data.order_no or generate_order_no()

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
        status=order_data.status or "pending",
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

    # 重新查询以加载关联数据
    result = await db.execute(
        select(DeliveryOrder)
        .options(selectinload(DeliveryOrder.items))
        .where(DeliveryOrder.id == order.id)
    )
    order_with_items = result.scalar_one()

    return order_with_items


@router.get("/{order_id}", response_model=DeliveryOrderWithItems)
async def get_delivery_order(
    order_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    获取送货单详情（包含明细）
    """
    order = await db.scalar(
        select(DeliveryOrder).where(DeliveryOrder.id == order_id)
    )

    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"送货单ID {order_id} 不存在"
        )

    # 加载明细
    items_result = await db.execute(
        select(DeliveryOrderItem).where(DeliveryOrderItem.delivery_order_id == order_id)
    )
    items = items_result.scalars().all()

    # 构建响应
    order_dict = {
        "id": order.id,
        "order_no": order.order_no,
        "customer_id": order.customer_id,
        "order_date": order.order_date,
        "delivery_date": order.delivery_date,
        "status": order.status,
        "total_amount": order.total_amount,
        "remark": order.remark,
        "created_by": order.created_by,
        "created_at": order.created_at,
        "updated_at": order.updated_at,
        "items": [
            {
                "id": item.id,
                "delivery_order_id": item.delivery_order_id,
                "product_id": item.product_id,
                "product": item.product.to_dict() if item.product else None,
                "quantity": float(item.quantity),
                "unit_price": float(item.unit_price),
                "amount": float(item.amount),
                "remark": item.remark,
                "created_at": item.created_at,
                "updated_at": item.updated_at
            }
            for item in items
        ]
    }

    return DeliveryOrderWithItems(**order_dict)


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
    if order.status != "pending":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"只有草稿状态的送货单可以修改，当前状态: {order.status}"
        )

    # 更新字段
    update_data = order_data.model_dump(exclude_unset=True, exclude={"items"})
    for field, value in update_data.items():
        setattr(order, field, value)

    # 更新明细
    if order_data.items:
        # 删除原有明细
        await db.execute(
            select(DeliveryOrderItem).where(DeliveryOrderItem.delivery_order_id == order_id)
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
    await db.refresh(order)

    return order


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
    if order.status != "pending":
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
    提交送货单（pending -> processing）
    """
    order = await db.scalar(
        select(DeliveryOrder).where(DeliveryOrder.id == order_id)
    )

    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"送货单ID {order_id} 不存在"
        )

    if order.status != "pending":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"只有草稿状态的送货单可以提交，当前状态: {order.status}"
        )

    order.status = "processing"
    await db.commit()
    await db.refresh(order)

    return order


@router.post("/{order_id}/confirm", response_model=DeliveryOrderResponse)
async def confirm_delivery_order(
    order_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    确认送货单（processing -> delivered）
    """
    order = await db.scalar(
        select(DeliveryOrder).where(DeliveryOrder.id == order_id)
    )

    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"送货单ID {order_id} 不存在"
        )

    if order.status != "processing":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"只有处理中状态的送货单可以确认，当前状态: {order.status}"
        )

    order.status = "delivered"
    order.delivery_date = datetime.now()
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
    order = await db.scalar(
        select(DeliveryOrder).where(DeliveryOrder.id == order_id)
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

    result = await db.execute(query)
    orders = result.scalars().all()

    return orders
