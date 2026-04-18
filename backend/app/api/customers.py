# -*- coding: utf-8 -*-
"""
客户管理 API 路由
"""
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_, func

from app.database import get_db
from app.models.models import Customer
from app.schemas.customer import (
    CustomerCreate, CustomerUpdate, CustomerResponse, CustomerListResponse,
    CustomerSearchParams, CustomerSimpleResponse
)

router = APIRouter()


@router.get("", response_model=CustomerListResponse)
async def list_customers(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    keyword: Optional[str] = Query(None, description="搜索关键词"),
    is_active: Optional[bool] = Query(None, description="是否启用"),
    db: AsyncSession = Depends(get_db)
):
    """
    获取客户列表

    - page: 页码，从1开始
    - page_size: 每页数量，默认20，最大100
    - keyword: 搜索关键词（搜索名称、编码、联系人、电话）
    - is_active: 筛选是否启用的客户
    """
    # 构建查询条件
    conditions = []
    if keyword:
        keyword_filter = or_(
            Customer.name.ilike(f"%{keyword}%"),
            Customer.code.ilike(f"%{keyword}%"),
            Customer.contact_person.ilike(f"%{keyword}%"),
            Customer.phone.ilike(f"%{keyword}%")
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

    total = await db.scalar(count_query)

    # 分页
    offset = (page - 1) * page_size
    query = query.offset(offset).limit(page_size)
    query = query.order_by(Customer.created_at.desc())

    result = await db.execute(query)
    customers = result.scalars().all()

    pages = (total + page_size - 1) // page_size

    return CustomerListResponse(
        data=customers,
        total=total,
        page=page,
        page_size=page_size,
        pages=pages
    )


@router.post("", response_model=CustomerResponse, status_code=status.HTTP_201_CREATED)
async def create_customer(
    customer_data: CustomerCreate,
    db: AsyncSession = Depends(get_db)
):
    """
    创建客户

    - name: 客户名称（必填）
    - code: 客户编码（可选，唯一）
    - contact_person: 联系人
    - phone: 联系电话
    - address: 地址
    - 其他字段...
    """
    # 检查编码是否已存在
    if customer_data.code:
        existing = await db.scalar(
            select(Customer).where(Customer.code == customer_data.code)
        )
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"客户编码 '{customer_data.code}' 已存在"
            )

    # 创建客户
    customer = Customer(**customer_data.model_dump())
    db.add(customer)
    await db.commit()
    await db.refresh(customer)

    return customer


@router.get("/{customer_id}", response_model=CustomerResponse)
async def get_customer(
    customer_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    获取客户详情

    - customer_id: 客户ID（路径参数）
    """
    customer = await db.scalar(
        select(Customer).where(Customer.id == customer_id)
    )

    if not customer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"客户ID {customer_id} 不存在"
        )

    return customer


@router.put("/{customer_id}", response_model=CustomerResponse)
async def update_customer(
    customer_id: int,
    customer_data: CustomerUpdate,
    db: AsyncSession = Depends(get_db)
):
    """
    更新客户

    - customer_id: 客户ID（路径参数）
    - 可更新字段：name, code, contact_person, phone, address, is_active 等
    """
    customer = await db.scalar(
        select(Customer).where(Customer.id == customer_id)
    )

    if not customer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"客户ID {customer_id} 不存在"
        )

    # 检查编码是否冲突
    if customer_data.code and customer_data.code != customer.code:
        existing = await db.scalar(
            select(Customer).where(
                and_(Customer.code == customer_data.code, Customer.id != customer_id)
            )
        )
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"客户编码 '{customer_data.code}' 已被其他客户使用"
            )

    # 更新字段
    update_data = customer_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(customer, field, value)

    await db.commit()
    await db.refresh(customer)

    return customer


@router.delete("/{customer_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_customer(
    customer_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    删除客户

    - customer_id: 客户ID（路径参数）
    - 注意：如果客户有关联的送货单，将无法删除
    """
    customer = await db.scalar(
        select(Customer).where(Customer.id == customer_id)
    )

    if not customer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"客户ID {customer_id} 不存在"
        )

    # 检查是否有关联的送货单
    from app.models.models import DeliveryOrder
    delivery_count = await db.scalar(
        select(func.count()).select_from(DeliveryOrder).where(DeliveryOrder.customer_id == customer_id)
    )

    if delivery_count and delivery_count > 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"客户 '{customer.name}' 有关联的送货单，无法删除"
        )

    await db.delete(customer)
    await db.commit()

    return None


@router.get("/search/simple", response_model=List[CustomerSimpleResponse])
async def search_customers_simple(
    keyword: Optional[str] = Query(None, description="搜索关键词"),
    limit: int = Query(20, ge=1, le=100, description="返回数量"),
    db: AsyncSession = Depends(get_db)
):
    """
    简单搜索客户（用于下拉选择）

    - keyword: 搜索关键词（搜索名称、编码）
    - limit: 返回数量限制
    - 返回简化字段：id, name, code
    """
    query = select(Customer).where(Customer.is_active == True)

    if keyword:
        query = query.where(
            or_(
                Customer.name.ilike(f"%{keyword}%"),
                Customer.code.ilike(f"%{keyword}%")
            )
        )

    query = query.limit(limit).order_by(Customer.name)

    result = await db.execute(query)
    customers = result.scalars().all()

    return [CustomerSimpleResponse.model_validate(c) for c in customers]
