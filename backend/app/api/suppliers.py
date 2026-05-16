# -*- coding: utf-8 -*-
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.models import Supplier
from app.schemas.supplier import (
    SupplierCreate,
    SupplierListResponse,
    SupplierResponse,
    SupplierSummary,
    SupplierUpdate,
)

router = APIRouter()


def _supplier_model_data(supplier_data) -> dict:
    data = supplier_data.model_dump(exclude_unset=True)

    if data.get("contact_person") is None and data.get("contact"):
        data["contact_person"] = data["contact"]
    if data.get("remark") is None and data.get("remarks"):
        data["remark"] = data["remarks"]

    model_fields = set(Supplier.__mapper__.columns.keys())
    return {field: value for field, value in data.items() if field in model_fields}


@router.get("", response_model=SupplierListResponse)
async def list_suppliers(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    keyword: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    level: Optional[str] = Query(None),
    is_active: Optional[bool] = Query(None),
    db: AsyncSession = Depends(get_db),
):
    conditions = []
    if keyword:
        conditions.append(
            or_(
                Supplier.name.ilike(f"%{keyword}%"),
                Supplier.contact_person.ilike(f"%{keyword}%"),
                Supplier.phone.ilike(f"%{keyword}%"),
            )
        )

    if is_active is not None:
        conditions.append(Supplier.is_active == is_active)

    query = select(Supplier)
    count_query = select(func.count()).select_from(Supplier)
    if conditions:
        query = query.where(and_(*conditions))
        count_query = count_query.where(and_(*conditions))

    total = await db.scalar(count_query)
    offset = (page - 1) * page_size
    result = await db.execute(
        query.order_by(Supplier.created_at.desc()).offset(offset).limit(page_size)
    )
    suppliers = result.scalars().all()
    pages = (total + page_size - 1) // page_size

    return SupplierListResponse(
        data=suppliers,
        total=total,
        page=page,
        page_size=page_size,
        pages=pages,
    )


@router.post("", response_model=SupplierResponse, status_code=status.HTTP_201_CREATED)
async def create_supplier(
    supplier_data: SupplierCreate,
    db: AsyncSession = Depends(get_db),
):
    supplier = Supplier(**_supplier_model_data(supplier_data))
    db.add(supplier)
    await db.commit()
    await db.refresh(supplier)
    return supplier


@router.get("/{supplier_id}", response_model=SupplierResponse)
async def get_supplier(
    supplier_id: int,
    db: AsyncSession = Depends(get_db),
):
    supplier = await db.scalar(select(Supplier).where(Supplier.id == supplier_id))
    if not supplier:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Supplier ID {supplier_id} not found",
        )
    return supplier


@router.put("/{supplier_id}", response_model=SupplierResponse)
async def update_supplier(
    supplier_id: int,
    supplier_data: SupplierUpdate,
    db: AsyncSession = Depends(get_db),
):
    supplier = await db.scalar(select(Supplier).where(Supplier.id == supplier_id))
    if not supplier:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Supplier ID {supplier_id} not found",
        )

    for field, value in _supplier_model_data(supplier_data).items():
        setattr(supplier, field, value)

    await db.commit()
    await db.refresh(supplier)
    return supplier


@router.delete("/{supplier_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_supplier(
    supplier_id: int,
    db: AsyncSession = Depends(get_db),
):
    supplier = await db.scalar(select(Supplier).where(Supplier.id == supplier_id))
    if not supplier:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Supplier ID {supplier_id} not found",
        )

    from app.models.models import Product

    product_count = await db.scalar(
        select(func.count())
        .select_from(Product)
        .where(Product.default_supplier_id == supplier_id)
    )
    if product_count and product_count > 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Supplier '{supplier.name}' has related products and cannot be deleted",
        )

    await db.delete(supplier)
    await db.commit()
    return None


@router.get("/search/simple", response_model=List[SupplierSummary])
async def search_suppliers_simple(
    keyword: Optional[str] = Query(None),
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    query = select(Supplier).where(Supplier.is_active == True)

    if keyword:
        query = query.where(
            or_(
                Supplier.name.ilike(f"%{keyword}%"),
                Supplier.contact_person.ilike(f"%{keyword}%"),
            )
        )

    result = await db.execute(query.limit(limit).order_by(Supplier.name))
    suppliers = result.scalars().all()
    return [SupplierSummary.model_validate(s) for s in suppliers]
