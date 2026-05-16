# -*- coding: utf-8 -*-
"""
Customer management API routes.
"""

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.models import Customer
from app.schemas.customer import (
    CustomerCreate,
    CustomerListResponse,
    CustomerResponse,
    CustomerSimpleResponse,
    CustomerUpdate,
)

router = APIRouter()


@router.get("", response_model=CustomerListResponse)
async def list_customers(
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Page size"),
    keyword: Optional[str] = Query(None, description="Search keyword"),
    is_active: Optional[bool] = Query(None, description="Active status"),
    db: AsyncSession = Depends(get_db),
):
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

    query = select(Customer)
    count_query = select(func.count()).select_from(Customer)
    if conditions:
        condition = and_(*conditions)
        query = query.where(condition)
        count_query = count_query.where(condition)

    total = await db.scalar(count_query)
    offset = (page - 1) * page_size
    query = query.order_by(Customer.created_at.desc()).offset(offset).limit(page_size)

    result = await db.execute(query)
    customers = result.scalars().all()
    pages = ((total or 0) + page_size - 1) // page_size

    return CustomerListResponse(
        data=customers,
        total=total or 0,
        page=page,
        page_size=page_size,
        pages=pages,
    )


@router.post("", response_model=CustomerResponse, status_code=status.HTTP_201_CREATED)
async def create_customer(
    customer_data: CustomerCreate,
    db: AsyncSession = Depends(get_db),
):
    if customer_data.code:
        existing = await db.scalar(
            select(Customer).where(Customer.code == customer_data.code)
        )
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"\u5ba2\u6237\u7f16\u7801 '{customer_data.code}' \u5df2\u5b58\u5728",
            )

    customer = Customer(**customer_data.model_dump())
    db.add(customer)
    await db.commit()
    await db.refresh(customer)

    return customer


@router.get("/search/simple", response_model=List[CustomerSimpleResponse])
async def search_customers_simple(
    keyword: Optional[str] = Query(None, description="Search keyword"),
    limit: int = Query(20, ge=1, le=100, description="Result limit"),
    db: AsyncSession = Depends(get_db),
):
    query = select(Customer).where(Customer.is_active == True)

    if keyword:
        query = query.where(
            or_(
                Customer.name.ilike(f"%{keyword}%"),
                Customer.code.ilike(f"%{keyword}%"),
            )
        )

    query = query.order_by(Customer.name).limit(limit)
    result = await db.execute(query)
    customers = result.scalars().all()

    return [CustomerSimpleResponse.model_validate(customer) for customer in customers]


@router.get("/{customer_id}", response_model=CustomerResponse)
async def get_customer(
    customer_id: int,
    db: AsyncSession = Depends(get_db),
):
    customer = await db.scalar(select(Customer).where(Customer.id == customer_id))

    if not customer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"\u5ba2\u6237 ID {customer_id} \u4e0d\u5b58\u5728",
        )

    return customer


@router.put("/{customer_id}", response_model=CustomerResponse)
async def update_customer(
    customer_id: int,
    customer_data: CustomerUpdate,
    db: AsyncSession = Depends(get_db),
):
    customer = await db.scalar(select(Customer).where(Customer.id == customer_id))

    if not customer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"\u5ba2\u6237 ID {customer_id} \u4e0d\u5b58\u5728",
        )

    if customer_data.code and customer_data.code != customer.code:
        existing = await db.scalar(
            select(Customer).where(
                and_(Customer.code == customer_data.code, Customer.id != customer_id)
            )
        )
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"\u5ba2\u6237\u7f16\u7801 '{customer_data.code}' \u5df2\u5b58\u5728",
            )

    update_data = customer_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(customer, field, value)

    await db.commit()
    await db.refresh(customer)

    return customer


@router.delete("/{customer_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_customer(
    customer_id: int,
    db: AsyncSession = Depends(get_db),
):
    customer = await db.scalar(select(Customer).where(Customer.id == customer_id))

    if not customer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"\u5ba2\u6237 ID {customer_id} \u4e0d\u5b58\u5728",
        )

    from app.models.models import DeliveryOrder

    delivery_count = await db.scalar(
        select(func.count())
        .select_from(DeliveryOrder)
        .where(DeliveryOrder.customer_id == customer_id)
    )

    if delivery_count and delivery_count > 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Customer '{customer.name}' has related delivery orders and cannot be deleted",
        )

    await db.delete(customer)
    await db.commit()

    return None
