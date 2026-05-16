# -*- coding: utf-8 -*-
"""
Inventory management API routes.
"""

from typing import Any, Dict, Optional

from fastapi import APIRouter, Body, Depends, HTTPException, Query, status
from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.models import Inventory, Product

router = APIRouter()


def serialize_product(product: Optional[Product]) -> Optional[Dict[str, Any]]:
    if not product:
        return None

    return {
        "id": product.id,
        "name": product.name,
        "code": product.code,
        "product_code": product.code,
        "category": product.category,
        "specification": product.specification,
        "unit": product.unit,
        "selling_price": (
            float(product.selling_price) if product.selling_price is not None else None
        ),
        "purchase_price": (
            float(product.purchase_price)
            if product.purchase_price is not None
            else None
        ),
        "is_active": product.is_active,
    }


def serialize_inventory(inventory: Inventory) -> Dict[str, Any]:
    product = getattr(inventory, "product", None)

    return {
        "id": inventory.id,
        "product_id": inventory.product_id,
        "product": serialize_product(product),
        "quantity": float(inventory.quantity or 0),
        "min_quantity": float(inventory.min_quantity or 0),
        "max_quantity": (
            float(inventory.max_quantity)
            if inventory.max_quantity is not None
            else None
        ),
        "location": inventory.location,
        "last_updated": (
            inventory.last_updated.isoformat() if inventory.last_updated else None
        ),
        "created_at": (
            inventory.created_at.isoformat() if inventory.created_at else None
        ),
        "updated_at": (
            inventory.updated_at.isoformat() if inventory.updated_at else None
        ),
    }


@router.get("")
async def list_inventory(
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Page size"),
    product_id: Optional[int] = Query(None, description="Product ID"),
    status_filter: Optional[str] = Query(
        None, alias="status", description="Stock status"
    ),
    keyword: Optional[str] = Query(None, description="Search keyword"),
    db: AsyncSession = Depends(get_db),
):
    conditions = []

    if product_id:
        conditions.append(Inventory.product_id == product_id)

    if keyword:
        conditions.append(
            or_(
                Product.name.ilike(f"%{keyword}%"),
                Product.code.ilike(f"%{keyword}%"),
            )
        )

    if status_filter == "low":
        conditions.append(Inventory.quantity < Inventory.min_quantity)
    elif status_filter == "normal":
        conditions.append(
            or_(
                Inventory.min_quantity.is_(None),
                Inventory.quantity >= Inventory.min_quantity,
            )
        )

    query = select(Inventory).join(Product, Inventory.product_id == Product.id)
    count_query = (
        select(func.count())
        .select_from(Inventory)
        .join(Product, Inventory.product_id == Product.id)
    )

    if conditions:
        condition = and_(*conditions)
        query = query.where(condition)
        count_query = count_query.where(condition)

    total = await db.scalar(count_query)
    offset = (page - 1) * page_size
    query = query.order_by(Inventory.updated_at.desc()).offset(offset).limit(page_size)

    result = await db.execute(query)
    inventory_items = result.scalars().unique().all()
    data = [serialize_inventory(item) for item in inventory_items]
    pages = ((total or 0) + page_size - 1) // page_size

    return {
        "data": data,
        "items": data,
        "total": total or 0,
        "page": page,
        "page_size": page_size,
        "pages": pages,
    }


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_inventory(
    inventory_data: Dict[str, Any] = Body(...),
    db: AsyncSession = Depends(get_db),
):
    product_id = inventory_data.get("product_id")
    product = await db.scalar(select(Product).where(Product.id == product_id))
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Product ID {product_id} does not exist",
        )

    existing = await db.scalar(
        select(Inventory).where(Inventory.product_id == product_id)
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Inventory for product ID {product_id} already exists",
        )

    inventory = Inventory(
        product_id=product_id,
        quantity=inventory_data.get("quantity", 0),
        min_quantity=inventory_data.get("min_quantity"),
        max_quantity=inventory_data.get("max_quantity"),
        location=inventory_data.get("location"),
    )
    db.add(inventory)
    await db.commit()
    await db.refresh(inventory)
    inventory.product = product

    return serialize_inventory(inventory)


@router.get("/low-stock")
async def get_low_stock_items(
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Inventory)
        .join(Product, Inventory.product_id == Product.id)
        .where(Inventory.quantity < Inventory.min_quantity)
    )
    inventory_items = result.scalars().unique().all()

    return [serialize_inventory(item) for item in inventory_items]


@router.get("/statistics")
async def get_inventory_statistics(
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(
            func.count(Inventory.id).label("total_products"),
            func.sum(Inventory.quantity).label("total_quantity"),
            func.sum(Inventory.quantity * Product.selling_price).label("total_amount"),
        ).join(Product, Inventory.product_id == Product.id)
    )
    stats = result.one()

    low_stock_count = await db.scalar(
        select(func.count())
        .select_from(Inventory)
        .where(Inventory.quantity < Inventory.min_quantity)
    )

    over_stock_count = await db.scalar(
        select(func.count())
        .select_from(Inventory)
        .where(Inventory.quantity > Inventory.max_quantity)
    )

    total_products = stats.total_products or 0
    low_stock_total = low_stock_count or 0
    over_stock_total = over_stock_count or 0

    return {
        "total_products": total_products,
        "total_quantity": float(stats.total_quantity or 0),
        "total_amount": float(stats.total_amount or 0),
        "low_stock_count": low_stock_total,
        "over_stock_count": over_stock_total,
        "normal_count": total_products - low_stock_total - over_stock_total,
    }


@router.get("/{inventory_id}")
async def get_inventory(
    inventory_id: int,
    db: AsyncSession = Depends(get_db),
):
    inventory = await db.scalar(select(Inventory).where(Inventory.id == inventory_id))

    if not inventory:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Inventory ID {inventory_id} does not exist",
        )

    return serialize_inventory(inventory)


@router.get("/product/{product_id}")
async def get_product_inventory(
    product_id: int,
    db: AsyncSession = Depends(get_db),
):
    inventory = await db.scalar(
        select(Inventory).where(Inventory.product_id == product_id)
    )

    if not inventory:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Product ID {product_id} has no inventory record",
        )

    return serialize_inventory(inventory)


@router.put("/{inventory_id}")
async def update_inventory(
    inventory_id: int,
    inventory_data: Dict[str, Any] = Body(...),
    db: AsyncSession = Depends(get_db),
):
    inventory = await db.scalar(select(Inventory).where(Inventory.id == inventory_id))

    if not inventory:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Inventory ID {inventory_id} does not exist",
        )

    for field in ("quantity", "min_quantity", "max_quantity", "location"):
        if field in inventory_data:
            setattr(inventory, field, inventory_data[field])

    await db.commit()
    await db.refresh(inventory)

    return serialize_inventory(inventory)
