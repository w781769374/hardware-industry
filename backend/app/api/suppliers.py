# -*- coding: utf-8 -*-
"""
供应商管理 API 路由
"""
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_, func

from app.database import get_db
from app.models.models import Supplier
from app.schemas.supplier import (
    SupplierCreate, SupplierUpdate, SupplierResponse, SupplierListResponse,
    SupplierSearchParams, SupplierSummary
)

router = APIRouter()


@router.get("", response_model=SupplierListResponse)
async def list_suppliers(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    keyword: Optional[str] = Query(None, description="搜索关键词"),
    category: Optional[str] = Query(None, description="分类"),
    level: Optional[str] = Query(None, description="等级"),
    is_active: Optional[bool] = Query(None, description="是否启用"),
    db: AsyncSession = Depends(get_db)
):
    """
    获取供应商列表

    - page: 页码，从1开始
    - page_size: 每页数量，默认20，最大100
    - keyword: 搜索关键词（搜索名称、编码、联系人）
    - category: 按分类筛选
    - level: 按等级筛选
    - is_active: 筛选是否启用的供应商
    """
    # 构建查询条件
    conditions = []
    if keyword:
        keyword_filter = or_(
            Supplier.name.ilike(f"%{keyword}%"),
            Supplier.code.ilike(f"%{keyword}%"),
            Supplier.contact_person.ilike(f"%{keyword}%")
        )
        conditions.append(keyword_filter)

    if category:
        conditions.append(Supplier.category == category)

    if level:
        conditions.append(Supplier.level == level)

    if is_active is not None:
        conditions.append(Supplier.is_active == is_active)

    # 构建查询
    query = select(Supplier)
    if conditions:
        query = query.where(and_(*conditions))

    # 统计总数
    count_query = select(func.count()).select_from(Supplier)
    if conditions:
        count_query = count_query.where(and_(*conditions))

    total = await db.scalar(count_query)

    # 分页
    offset = (page - 1) * page_size
    query = query.offset(offset).limit(page_size)
    query = query.order_by(Supplier.created_at.desc())

    result = await db.execute(query)
    suppliers = result.scalars().all()

    pages = (total + page_size - 1) // page_size

    return SupplierListResponse(
        data=suppliers,
        total=total,
        page=page,
        page_size=page_size,
        pages=pages
    )


@router.post("", response_model=SupplierResponse, status_code=status.HTTP_201_CREATED)
async def create_supplier(
    supplier_data: SupplierCreate,
    db: AsyncSession = Depends(get_db)
):
    """
    创建供应商

    - name: 供应商名称（必填）
    - code: 供应商编码（可选，唯一）
    - contact_person: 联系人
    - phone: 联系电话
    - address: 地址
    - 其他字段...
    """
    # 检查编码是否已存在
    if supplier_data.code:
        existing = await db.scalar(
            select(Supplier).where(Supplier.code == supplier_data.code)
        )
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"供应商编码 '{supplier_data.code}' 已存在"
            )

    # 创建供应商
    supplier = Supplier(**supplier_data.model_dump())
    db.add(supplier)
    await db.commit()
    await db.refresh(supplier)

    return supplier


@router.get("/{supplier_id}", response_model=SupplierResponse)
async def get_supplier(
    supplier_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    获取供应商详情

    - supplier_id: 供应商ID（路径参数）
    """
    supplier = await db.scalar(
        select(Supplier).where(Supplier.id == supplier_id)
    )

    if not supplier:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"供应商ID {supplier_id} 不存在"
        )

    return supplier


@router.put("/{supplier_id}", response_model=SupplierResponse)
async def update_supplier(
    supplier_id: int,
    supplier_data: SupplierUpdate,
    db: AsyncSession = Depends(get_db)
):
    """
    更新供应商

    - supplier_id: 供应商ID（路径参数）
    - 可更新字段：name, code, contact_person, phone, address, is_active 等
    """
    supplier = await db.scalar(
        select(Supplier).where(Supplier.id == supplier_id)
    )

    if not supplier:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"供应商ID {supplier_id} 不存在"
        )

    # 检查编码是否冲突
    if supplier_data.code and supplier_data.code != supplier.code:
        existing = await db.scalar(
            select(Supplier).where(
                and_(Supplier.code == supplier_data.code, Supplier.id != supplier_id)
            )
        )
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"供应商编码 '{supplier_data.code}' 已被其他供应商使用"
            )

    # 更新字段
    update_data = supplier_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(supplier, field, value)

    await db.commit()
    await db.refresh(supplier)

    return supplier


@router.delete("/{supplier_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_supplier(
    supplier_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    删除供应商

    - supplier_id: 供应商ID（路径参数）
    - 注意：如果供应商有关联的产品，将无法删除
    """
    supplier = await db.scalar(
        select(Supplier).where(Supplier.id == supplier_id)
    )

    if not supplier:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"供应商ID {supplier_id} 不存在"
        )

    # 检查是否有关联的产品
    from app.models.models import Product
    product_count = await db.scalar(
        select(func.count()).select_from(Product).where(Product.default_supplier_id == supplier_id)
    )

    if product_count and product_count > 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"供应商 '{supplier.name}' 有关联的产品，无法删除"
        )

    await db.delete(supplier)
    await db.commit()

    return None


@router.get("/search/simple", response_model=List[SupplierSummary])
async def search_suppliers_simple(
    keyword: Optional[str] = Query(None, description="搜索关键词"),
    limit: int = Query(20, ge=1, le=100, description="返回数量"),
    db: AsyncSession = Depends(get_db)
):
    """
    简单搜索供应商（用于下拉选择）

    - keyword: 搜索关键词（搜索名称、编码）
    - limit: 返回数量限制
    - 返回简化字段：id, name, code, contact_person
    """
    query = select(Supplier).where(Supplier.is_active == True)

    if keyword:
        query = query.where(
            or_(
                Supplier.name.ilike(f"%{keyword}%"),
                Supplier.code.ilike(f"%{keyword}%")
            )
        )

    query = query.limit(limit).order_by(Supplier.name)

    result = await db.execute(query)
    suppliers = result.scalars().all()

    return [SupplierSummary.model_validate(s) for s in suppliers]
