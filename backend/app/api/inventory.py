# -*- coding: utf-8 -*-
"""
库存管理 API 路由
"""
from typing import Optional, List
from datetime import datetime
from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_, func

from app.database import get_db
from app.models.models import Inventory, Product
from app.schemas.inventory import (
    InventoryCreate, InventoryUpdate, InventoryResponse, InventoryListResponse,
    InventorySearchParams, InventoryAdjustmentRequest, InventoryTransferRequest,
    InventoryCheckRequest, InventoryWarningItem, InventoryStatistics
)

router = APIRouter()


@router.get("", response_model=InventoryListResponse)
async def list_inventory(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    product_id: Optional[int] = Query(None, description="产品ID"),
    status: Optional[str] = Query(None, description="状态: normal/low/over"),
    keyword: Optional[str] = Query(None, description="搜索关键词"),
    db: AsyncSession = Depends(get_db)
):
    """
    获取库存列表
    """
    conditions = []

    if product_id:
        conditions.append(Inventory.product_id == product_id)

    if keyword:
        keyword_filter = or_(
            Product.name.ilike(f"%{keyword}%"),
            Product.code.ilike(f"%{keyword}%")
        )
        conditions.append(keyword_filter)

    query = select(Inventory).join(Product, Inventory.product_id == Product.id)
    if conditions:
        query = query.where(and_(*conditions))

    count_query = select(func.count()).select_from(Inventory)
    if product_id:
        count_query = count_query.where(Inventory.product_id == product_id)

    total = await db.scalar(count_query)

    offset = (page - 1) * page_size
    query = query.offset(offset).limit(page_size)
    query = query.order_by(Inventory.updated_at.desc())

    result = await db.execute(query)
    inventory_items = result.scalars().all()

    pages = (total + page_size - 1) // page_size

    return InventoryListResponse(
        data=inventory_items,
        total=total,
        page=page,
        page_size=page_size,
        pages=pages
    )


@router.post("", response_model=InventoryResponse, status_code=status.HTTP_201_CREATED)
async def create_inventory(
    inventory_data: InventoryCreate,
    db: AsyncSession = Depends(get_db)
):
    """
    创建库存记录
    """
    # 验证产品是否存在
    product = await db.scalar(
        select(Product).where(Product.id == inventory_data.product_id)
    )
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"产品ID {inventory_data.product_id} 不存在"
        )

    # 检查是否已存在该产品的库存记录
    existing = await db.scalar(
        select(Inventory).where(Inventory.product_id == inventory_data.product_id)
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"产品ID {inventory_data.product_id} 的库存记录已存在"
        )

    # 创建库存记录
    inventory = Inventory(**inventory_data.model_dump())
    db.add(inventory)
    await db.commit()
    await db.refresh(inventory)

    return inventory


@router.get("/{inventory_id}", response_model=InventoryResponse)
async def get_inventory(
    inventory_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    获取库存详情
    """
    inventory = await db.scalar(
        select(Inventory).where(Inventory.id == inventory_id)
    )

    if not inventory:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"库存ID {inventory_id} 不存在"
        )

    return inventory


@router.get("/product/{product_id}", response_model=InventoryResponse)
async def get_product_inventory(
    product_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    获取指定产品的库存
    """
    inventory = await db.scalar(
        select(Inventory).where(Inventory.product_id == product_id)
    )

    if not inventory:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"产品ID {product_id} 没有库存记录"
        )

    return inventory


@router.put("/{inventory_id}", response_model=InventoryResponse)
async def update_inventory(
    inventory_id: int,
    inventory_data: InventoryUpdate,
    db: AsyncSession = Depends(get_db)
):
    """
    更新库存
    """
    inventory = await db.scalar(
        select(Inventory).where(Inventory.id == inventory_id)
    )

    if not inventory:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"库存ID {inventory_id} 不存在"
        )

    # 更新字段
    update_data = inventory_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        if value is not None:
            setattr(inventory, field, value)

    inventory.last_check_date = datetime.now()
    await db.commit()
    await db.refresh(inventory)

    return inventory


@router.get("/low-stock", response_model=List[InventoryWarningItem])
async def get_low_stock_items(
    db: AsyncSession = Depends(get_db)
):
    """
    获取低库存预警列表
    """
    result = await db.execute(
        select(Inventory, Product).join(Product, Inventory.product_id == Product.id).where(
            Inventory.current_quantity < Inventory.min_stock
        )
    )
    items = result.all()

    return [
        InventoryWarningItem(
            inventory_id=inv.id,
            product_id=inv.product_id,
            product_name=prod.name,
            product_code=prod.code,
            current_quantity=inv.current_quantity,
            min_stock=inv.min_stock,
            safety_stock=inv.safety_stock,
            warning_type="low"
        )
        for inv, prod in items
    ]


@router.get("/statistics", response_model=InventoryStatistics)
async def get_inventory_statistics(
    db: AsyncSession = Depends(get_db)
):
    """
    获取库存统计
    """
    result = await db.execute(
        select(
            func.count(Inventory.id).label("total_products"),
            func.sum(Inventory.current_quantity).label("total_quantity"),
            func.sum(Inventory.current_quantity * Product.selling_price).label("total_amount")
        ).join(Product, Inventory.product_id == Product.id)
    )
    stats = result.one()

    # 统计低库存数量
    low_stock_count = await db.scalar(
        select(func.count()).select_from(Inventory).where(
            Inventory.current_quantity < Inventory.min_stock
        )
    )

    # 统计超储数量
    over_stock_count = await db.scalar(
        select(func.count()).select_from(Inventory).where(
            Inventory.current_quantity > Inventory.max_stock
        )
    )

    return InventoryStatistics(
        total_products=stats.total_products or 0,
        total_quantity=stats.total_quantity or 0,
        total_amount=stats.total_amount or 0,
        low_stock_count=low_stock_count or 0,
        over_stock_count=over_stock_count or 0,
        normal_count=(stats.total_products or 0) - (low_stock_count or 0) - (over_stock_count or 0)
    )
