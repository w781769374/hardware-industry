# -*- coding: utf-8 -*-
"""
产品管理 API 路由
"""
from datetime import date
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_, func

from app.database import get_db
from app.models.models import Customer, Product
from app.schemas.product import (
    ProductCreate, ProductUpdate, ProductResponse, ProductListResponse,
    ProductSearchParams, ProductSummary
)

router = APIRouter()


def _product_model_data(product_data) -> dict:
    data = product_data.model_dump(exclude_unset=True)

    if data.get("product_code") is None and data.get("code"):
        data["product_code"] = data["code"]
    if data.get("selling_price") is None and data.get("unit_price") is not None:
        data["selling_price"] = data["unit_price"]
    if data.get("purchase_price") is None and data.get("cost_price") is not None:
        data["purchase_price"] = data["cost_price"]

    model_fields = set(Product.__mapper__.columns.keys())
    return {field: value for field, value in data.items() if field in model_fields}


async def generate_product_code(db: AsyncSession) -> str:
    today = date.today()
    date_prefix = f"P{today.strftime('%Y%m%d')}"
    result = await db.execute(
        select(Product.product_code)
        .where(Product.product_code.like(f"{date_prefix}%"))
        .order_by(Product.product_code.desc())
    )
    last_code = result.scalar()
    if last_code:
        try:
            new_seq = int(last_code[-4:]) + 1
        except ValueError:
            new_seq = 1
    else:
        new_seq = 1
    return f"{date_prefix}{new_seq:04d}"


async def ensure_customer_exists(db: AsyncSession, customer_id: Optional[int]) -> None:
    if customer_id is None:
        return
    customer = await db.scalar(select(Customer).where(Customer.id == customer_id))
    if not customer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Customer ID {customer_id} does not exist",
        )


@router.get("", response_model=ProductListResponse)
async def list_products(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    keyword: Optional[str] = Query(None, description="搜索关键词"),
    product_code: Optional[str] = Query(None, description="产品编号"),
    category: Optional[str] = Query(None, description="分类"),
    brand: Optional[str] = Query(None, description="品牌"),
    customer_id: Optional[int] = Query(None, description="客户ID"),
    is_active: Optional[bool] = Query(None, description="是否启用"),
    db: AsyncSession = Depends(get_db)
):
    """
    获取产品列表

    - page: 页码，从1开始
    - page_size: 每页数量，默认20，最大100
    - keyword: 搜索关键词（搜索名称、编码、规格）
    - product_code: 按产品编号筛选
    - category: 按分类筛选
    - brand: 按品牌筛选
    - is_active: 筛选是否启用的产品
    """
    # 构建查询条件
    conditions = []
    if keyword:
        keyword_filter = or_(
            Product.name.ilike(f"%{keyword}%"),
            Product.product_code.ilike(f"%{keyword}%"),
            Product.specification.ilike(f"%{keyword}%")
        )
        conditions.append(keyword_filter)

    if product_code:
        conditions.append(Product.product_code.ilike(f"%{product_code}%"))

    if category:
        conditions.append(Product.category == category)

    if customer_id is not None:
        conditions.append(Product.customer_id == customer_id)

    if is_active is not None:
        conditions.append(Product.is_active == is_active)

    # 构建查询
    query = select(Product)
    if conditions:
        query = query.where(and_(*conditions))

    # 统计总数
    count_query = select(func.count()).select_from(Product)
    if conditions:
        count_query = count_query.where(and_(*conditions))

    total = await db.scalar(count_query)

    # 分页
    offset = (page - 1) * page_size
    query = query.offset(offset).limit(page_size)
    query = query.order_by(Product.created_at.desc())

    result = await db.execute(query)
    products = result.scalars().all()

    pages = (total + page_size - 1) // page_size

    return ProductListResponse(
        data=products,
        total=total,
        page=page,
        page_size=page_size,
        pages=pages
    )


@router.post("", response_model=ProductResponse, status_code=status.HTTP_201_CREATED)
async def create_product(
    product_data: ProductCreate,
    db: AsyncSession = Depends(get_db)
):
    """
    创建产品

    - name: 产品名称（必填）
    - product_code: 产品编号（可选，唯一）
    - code: 产品编码（可选）
    - category: 分类
    - specification: 规格型号
    - unit: 单位
    - 其他字段...
    """
    # 检查产品编号是否已存在
    product_model_data = _product_model_data(product_data)
    product_code = product_model_data.get("product_code")
    await ensure_customer_exists(db, product_model_data.get("customer_id"))

    if not product_code:
        product_code = await generate_product_code(db)
        product_model_data["product_code"] = product_code

    if product_code:
        existing = await db.scalar(
            select(Product).where(Product.product_code == product_code)
        )
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"产品编号 '{product_code}' 已存在"
            )

    # 创建产品
    product = Product(**product_model_data)
    db.add(product)
    await db.commit()
    await db.refresh(product)

    return product


@router.get("/{product_id}", response_model=ProductResponse)
async def get_product(
    product_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    获取产品详情

    - product_id: 产品ID（路径参数）
    """
    product = await db.scalar(
        select(Product).where(Product.id == product_id)
    )

    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"产品ID {product_id} 不存在"
        )

    return product


@router.put("/{product_id}", response_model=ProductResponse)
async def update_product(
    product_id: int,
    product_data: ProductUpdate,
    db: AsyncSession = Depends(get_db)
):
    """
    更新产品

    - product_id: 产品ID（路径参数）
    - 可更新字段：name, code, category, specification, unit, price等
    """
    product = await db.scalar(
        select(Product).where(Product.id == product_id)
    )

    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"产品ID {product_id} 不存在"
        )

    # 检查产品编号是否冲突
    product_model_data = _product_model_data(product_data)
    product_code = product_model_data.get("product_code")
    await ensure_customer_exists(db, product_model_data.get("customer_id"))

    if product_code and product_code != product.product_code:
        existing = await db.scalar(
            select(Product).where(
                and_(Product.product_code == product_code, Product.id != product_id)
            )
        )
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"产品编号 '{product_code}' 已被其他产品使用"
            )

    # 更新字段
    for field, value in product_model_data.items():
        setattr(product, field, value)

    await db.commit()
    await db.refresh(product)

    return product


@router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_product(
    product_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    删除产品

    - product_id: 产品ID（路径参数）
    - 注意：如果产品有关联的库存或送货单，将无法删除
    """
    product = await db.scalar(
        select(Product).where(Product.id == product_id)
    )

    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"产品ID {product_id} 不存在"
        )

    # 检查是否有关联的库存记录
    from app.models.models import Inventory
    inventory_count = await db.scalar(
        select(func.count()).select_from(Inventory).where(Inventory.product_id == product_id)
    )

    if inventory_count and inventory_count > 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"产品 '{product.name}' 有关联的库存记录，无法删除"
        )

    # 检查是否有关联的送货单明细
    from app.models.models import DeliveryOrderItem
    delivery_item_count = await db.scalar(
        select(func.count()).select_from(DeliveryOrderItem).where(DeliveryOrderItem.product_id == product_id)
    )

    if delivery_item_count and delivery_item_count > 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"产品 '{product.name}' 有关联的送货单记录，无法删除"
        )

    await db.delete(product)
    await db.commit()

    return None


@router.get("/search/simple", response_model=List[ProductSummary])
async def search_products_simple(
    keyword: Optional[str] = Query(None, description="搜索关键词"),
    category: Optional[str] = Query(None, description="分类"),
    limit: int = Query(20, ge=1, le=100, description="返回数量"),
    db: AsyncSession = Depends(get_db)
):
    """
    简单搜索产品（用于下拉选择）

    - keyword: 搜索关键词（搜索名称、编码、规格）
    - category: 按分类筛选
    - limit: 返回数量限制
    - 返回简化字段：id, name, product_code, code, specification, unit
    """
    query = select(Product).where(Product.is_active == True)

    if keyword:
        query = query.where(
            or_(
                Product.name.ilike(f"%{keyword}%"),
                Product.product_code.ilike(f"%{keyword}%"),
                Product.specification.ilike(f"%{keyword}%")
            )
        )

    if category:
        query = query.where(Product.category == category)

    query = query.limit(limit).order_by(Product.name)

    result = await db.execute(query)
    products = result.scalars().all()

    return [ProductSummary.model_validate(p) for p in products]
