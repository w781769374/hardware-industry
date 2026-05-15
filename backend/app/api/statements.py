# -*- coding: utf-8 -*-
"""
对账单管理 API 路由
"""
from typing import Optional, List
from datetime import date, datetime
from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_, func
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.models.models import Statement, DeliveryOrder, DeliveryOrderItem, Customer
from app.schemas.statement import (
    StatementCreate, StatementUpdate, StatementResponse, StatementListResponse,
    StatementSearchParams, StatementPreviewRequest, StatementPreviewResponse,
    StatementConfirmRequest, StatementSettleRequest, StatementWithItems
)

router = APIRouter()


async def generate_statement_no(db: AsyncSession) -> str:
    """生成对账单号，格式：DZ + 年月日 + 4位流水号

    示例：DZ202504190001
    """
    from datetime import date
    today = date.today()
    date_prefix = f"DZ{today.strftime('%Y%m%d')}"

    # 查询当天最大的流水号
    result = await db.execute(
        select(Statement.statement_no).where(
            Statement.statement_no.like(f"{date_prefix}%")
        ).order_by(Statement.statement_no.desc())
    )
    last_statement = result.scalar()

    if last_statement:
        # 提取流水号并加1
        try:
            last_seq = int(last_statement[-4:])
            new_seq = last_seq + 1
        except ValueError:
            new_seq = 1
    else:
        new_seq = 1

    return f"{date_prefix}{new_seq:04d}"


@router.get("", response_model=StatementListResponse)
async def list_statements(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    customer_id: Optional[int] = Query(None, description="客户ID"),
    # year/month 从 period_start 计算得出，不需要单独传参
    status: Optional[str] = Query(None, description="状态: draft/confirmed/sent/settled"),
    period_start: Optional[date] = Query(None, description="开始日期"),
    period_end: Optional[date] = Query(None, description="结束日期"),
    keyword: Optional[str] = Query(None, description="搜索关键词"),
    db: AsyncSession = Depends(get_db)
):
    """
    获取对账单列表
    """
    conditions = []

    if customer_id:
        conditions.append(Statement.customer_id == customer_id)

    # year/month 从 period_start 计算得出，暂不支持直接查询

    if status:
        conditions.append(Statement.status == status)

    if period_start:
        conditions.append(Statement.period_start >= period_start)

    if period_end:
        conditions.append(Statement.period_end <= period_end)

    if keyword:
        keyword_filter = or_(
            Statement.statement_no.ilike(f"%{keyword}%"),
            Statement.customer.has(Customer.name.ilike(f"%{keyword}%"))
        )
        conditions.append(keyword_filter)

    query = select(Statement)
    if conditions:
        query = query.where(and_(*conditions))

    count_query = select(func.count()).select_from(Statement)
    if conditions:
        count_query = count_query.where(and_(*conditions))

    total = await db.scalar(count_query)

    offset = (page - 1) * page_size
    query = query.offset(offset).limit(page_size)
    query = query.order_by(Statement.created_at.desc())

    result = await db.execute(query)
    statements = result.scalars().all()

    pages = (total + page_size - 1) // page_size

    return StatementListResponse(
        data=statements,
        total=total,
        page=page,
        page_size=page_size,
        pages=pages
    )


@router.post("/preview", response_model=StatementPreviewResponse)
async def preview_statement_before_id(
    preview_data: StatementPreviewRequest,
    db: AsyncSession = Depends(get_db)
):
    customer = await db.scalar(
        select(Customer).where(Customer.id == preview_data.customer_id)
    )
    if not customer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"客户ID {preview_data.customer_id} 不存在"
        )

    result = await db.execute(
        select(DeliveryOrder)
        .options(selectinload(DeliveryOrder.items).selectinload(DeliveryOrderItem.product))
        .where(
            and_(
                DeliveryOrder.customer_id == preview_data.customer_id,
                DeliveryOrder.status == "confirmed",
                DeliveryOrder.order_date >= preview_data.period_start,
                DeliveryOrder.order_date <= preview_data.period_end
            )
        )
        .order_by(DeliveryOrder.order_date, DeliveryOrder.order_no)
    )
    delivery_orders = result.scalars().all()

    if not delivery_orders:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="没有送货单"
        )

    opening_balance = Decimal("0")
    current_amount = sum(order.total_amount for order in delivery_orders)

    return StatementPreviewResponse(
        customer_id=preview_data.customer_id,
        customer_name=customer.name,
        period_start=preview_data.period_start,
        period_end=preview_data.period_end,
        opening_balance=opening_balance,
        items=[
            {
                "id": order.id,
                "delivery_order_id": order.id,
                "delivery_no": order.order_no,
                "delivery_date": order.order_date,
                "amount": float(order.total_amount)
            }
            for order in delivery_orders
        ],
        current_amount=current_amount,
        total_receivable=opening_balance + current_amount
    )


@router.get("/customer/{customer_id}", response_model=StatementListResponse)
async def get_customer_statements(
    customer_id: int,
    db: AsyncSession = Depends(get_db)
):
    customer = await db.scalar(select(Customer).where(Customer.id == customer_id))
    if not customer:
        return StatementListResponse(data=[], total=0, page=1, page_size=20, pages=0)

    result = await db.execute(
        select(Statement)
        .where(Statement.customer_id == customer_id)
        .order_by(Statement.created_at.desc())
    )
    statements = result.scalars().all()

    return StatementListResponse(
        data=statements,
        total=len(statements),
        page=1,
        page_size=20,
        pages=1 if statements else 0
    )


@router.post("", response_model=StatementResponse, status_code=status.HTTP_201_CREATED)
async def create_statement(
    statement_data: StatementCreate,
    db: AsyncSession = Depends(get_db)
):
    """
    创建对账单
    """
    # 验证客户是否存在
    if statement_data.period_end < statement_data.period_start:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="对账结束日期不能早于开始日期"
        )

    customer = await db.scalar(select(Customer).where(Customer.id == statement_data.customer_id))
    if not customer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"客户ID {statement_data.customer_id} 不存在"
        )

    # 生成对账单号
    statement_no = statement_data.statement_no or await generate_statement_no(db)

    # 检查单号是否已存在
    existing = await db.scalar(select(Statement).where(Statement.statement_no == statement_no))
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"对账单号 '{statement_no}' 已存在"
        )

    # 计算期间内送货单金额
    opening_balance = Decimal("0")
    delivery_order_ids = statement_data.delivery_order_ids or []
    if not delivery_order_ids:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="请选择需要对账的送货单"
        )

    # 获取期间内的送货单
    result = await db.execute(
        select(DeliveryOrder)
        .options(selectinload(DeliveryOrder.items).selectinload(DeliveryOrderItem.product))
        .where(
            and_(
                DeliveryOrder.id.in_(delivery_order_ids),
                DeliveryOrder.customer_id == statement_data.customer_id,
                DeliveryOrder.status == "confirmed",
                DeliveryOrder.order_date >= statement_data.period_start,
                DeliveryOrder.order_date <= statement_data.period_end
            )
        )
        .order_by(DeliveryOrder.order_date, DeliveryOrder.order_no)
    )
    delivery_orders = result.scalars().all()
    if len(delivery_orders) != len(set(delivery_order_ids)):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="送货单必须属于该客户、处于已确认状态，并位于对账期间内"
        )

    current_amount = sum((order.total_amount or Decimal("0")) for order in delivery_orders)

    total_receivable = opening_balance + current_amount

    # 从 period_start 计算 year 和 month
    year = statement_data.period_start.year
    month = statement_data.period_start.month

    # 创建对账单
    statement = Statement(
        statement_no=statement_no,
        customer_id=statement_data.customer_id,
        period_start=statement_data.period_start,
        period_end=statement_data.period_end,
        year=year,
        month=month,
        opening_balance=opening_balance,
        current_amount=current_amount,
        total_receivable=total_receivable,
        closing_balance=total_receivable,  # 初始期末欠款等于应收合计
        delivery_count=0,  # 可后续计算
        status="draft",
        remark=statement_data.remark,
        created_by=statement_data.created_by
    )
    statement.total_amount = current_amount
    statement.delivery_count = len(delivery_orders)
    db.add(statement)
    await db.flush()
    for order in delivery_orders:
        order.status = "reconciled"
        order.statement_id = statement.id
    await db.commit()
    await db.refresh(statement)

    # 重新查询以获取完整的对账单信息
    result = await db.execute(
        select(Statement).where(Statement.id == statement.id)
    )
    statement_with_details = result.scalar_one()

    return statement_with_details


@router.get("/{statement_id}", response_model=StatementWithItems)
async def get_statement(
    statement_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    获取对账单详情（包含明细）
    """
    statement = await db.scalar(
        select(Statement)
        .options(selectinload(Statement.customer))
        .where(Statement.id == statement_id)
    )

    if not statement:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"对账单ID {statement_id} 不存在"
        )

    # 获取期间的送货单明细
    result = await db.execute(
        select(DeliveryOrder)
        .options(selectinload(DeliveryOrder.items).selectinload(DeliveryOrderItem.product))
        .where(
            and_(
                DeliveryOrder.statement_id == statement.id,
                DeliveryOrder.status == "reconciled",
            )
        )
        .order_by(DeliveryOrder.order_date, DeliveryOrder.order_no)
    )
    delivery_orders = result.scalars().all()

    # 构建响应
    return StatementWithItems(
        id=statement.id,
        statement_no=statement.statement_no,
        customer_id=statement.customer_id,
        period_start=statement.period_start,
        period_end=statement.period_end,
        year=statement.year,
        month=statement.month,
        customer_name=statement.customer.name if statement.customer else None,
        customer_code=statement.customer.code if statement.customer else None,
        start_date=statement.start_date,
        end_date=statement.end_date,
        # year/month 从 period_start 计算，不需要显式赋值
        opening_balance=statement.opening_balance,
        current_amount=statement.current_amount,
        total_receivable=statement.total_receivable,
        received_amount=statement.received_amount,
        closing_balance=statement.closing_balance,
        total_amount=statement.total_amount,
        delivery_count=len(delivery_orders),
        status=statement.status,
        remark=statement.remark,
        created_by=statement.created_by,
        created_at=statement.created_at,
        updated_at=statement.updated_at,
        items=[
            {
                "id": order.id,
                "delivery_order_id": order.id,
                "delivery_no": order.order_no,
                "delivery_date": order.order_date,
                "amount": float(order.total_amount)
            }
            for order in delivery_orders
        ]
    )


@router.put("/{statement_id}", response_model=StatementResponse)
async def update_statement(
    statement_id: int,
    statement_data: StatementUpdate,
    db: AsyncSession = Depends(get_db)
):
    """
    更新对账单
    """
    statement = await db.scalar(
        select(Statement).where(Statement.id == statement_id)
    )

    if not statement:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"对账单ID {statement_id} 不存在"
        )

    # 只有草稿状态可以修改
    if statement.status != "draft":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"不能修改关键信息，当前状态: {statement.status}"
        )

    # 更新字段
    update_data = statement_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        if value is not None:
            setattr(statement, field, value)

    # 重新计算应收合计
    statement.total_receivable = statement.opening_balance + statement.current_amount
    statement.closing_balance = statement.total_receivable - statement.received_amount

    await db.commit()
    await db.refresh(statement)

    return statement


@router.delete("/{statement_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_statement(
    statement_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    删除对账单
    """
    statement = await db.scalar(
        select(Statement).where(Statement.id == statement_id)
    )

    if not statement:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"对账单ID {statement_id} 不存在"
        )

    # 只有草稿状态可以删除
    if statement.status != "draft":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"不能删除，当前状态: {statement.status}"
        )

    result = await db.execute(
        select(DeliveryOrder).where(DeliveryOrder.statement_id == statement.id)
    )
    delivery_orders = result.scalars().all()
    for order in delivery_orders:
        order.status = "confirmed"
        order.statement_id = None

    await db.delete(statement)
    await db.commit()

    return None


@router.post("/{statement_id}/confirm", response_model=StatementResponse)
async def confirm_statement(
    statement_id: int,
    confirm_data: Optional[StatementConfirmRequest] = None,
    db: AsyncSession = Depends(get_db)
):
    """
    确认对账单（draft -> confirmed）
    """
    statement = await db.scalar(
        select(Statement).where(Statement.id == statement_id)
    )

    if not statement:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"对账单ID {statement_id} 不存在"
        )

    if statement.status != "draft":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"只有草稿状态的对账单可以确认，当前状态: {statement.status}"
        )

    statement.status = "confirmed"
    statement.confirmed_by = confirm_data.confirmed_by if confirm_data else None
    statement.confirmed_at = datetime.now()

    await db.commit()
    await db.refresh(statement)

    return statement


@router.post("/{statement_id}/paid", response_model=StatementResponse)
async def mark_statement_paid(
    statement_id: int,
    db: AsyncSession = Depends(get_db)
):
    statement = await db.scalar(
        select(Statement).where(Statement.id == statement_id)
    )

    if not statement:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"对账单ID {statement_id} 不存在"
        )

    if statement.status != "confirmed":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"只有已确认状态的对账单可以标记为已付款，当前状态: {statement.status}"
        )

    statement.status = "paid"
    statement.settled_at = datetime.now()

    await db.commit()
    await db.refresh(statement)

    return statement


@router.post("/{statement_id}/send", response_model=StatementResponse)
async def send_statement(
    statement_id: int,
    sent_by: Optional[str] = Query(None, description="发送人"),
    db: AsyncSession = Depends(get_db)
):
    """
    发送对账单（confirmed -> sent）
    """
    statement = await db.scalar(
        select(Statement).where(Statement.id == statement_id)
    )

    if not statement:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"对账单ID {statement_id} 不存在"
        )

    if statement.status != "confirmed":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"只有已确认状态的对账单可以发送，当前状态: {statement.status}"
        )

    statement.status = "sent"
    statement.sent_at = datetime.now()
    statement.sent_by = sent_by

    await db.commit()
    await db.refresh(statement)

    return statement


@router.post("/{statement_id}/settle", response_model=StatementResponse)
async def settle_statement(
    statement_id: int,
    settle_data: StatementSettleRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    结清对账单（sent -> settled）
    """
    statement = await db.scalar(
        select(Statement).where(Statement.id == statement_id)
    )

    if not statement:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"对账单ID {statement_id} 不存在"
        )

    if statement.status != "sent":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"只有已发送状态的对账单可以结清，当前状态: {statement.status}"
        )

    statement.status = "settled"
    statement.received_amount = settle_data.received_amount
    statement.closing_balance = statement.total_receivable - settle_data.received_amount
    statement.settled_at = datetime.now()

    await db.commit()
    await db.refresh(statement)

    return statement


@router.post("/preview", response_model=StatementPreviewResponse)
async def preview_statement(
    preview_data: StatementPreviewRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    预览对账单（根据期间计算应收明细）
    """
    # 验证客户存在
    customer = await db.scalar(
        select(Customer).where(Customer.id == preview_data.customer_id)
    )
    if not customer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"客户ID {preview_data.customer_id} 不存在"
        )

    # 计算期初欠款（该期间之前的未收金额）
    result = await db.execute(
        select(func.sum(Statement.closing_balance)).where(
            and_(
                Statement.customer_id == preview_data.customer_id,
                Statement.period_end < preview_data.period_start,
                Statement.status != "cancelled"
            )
        )
    )
    opening_balance = result.scalar() or Decimal("0")

    # 获取期间内的送货单明细
    result = await db.execute(
        select(DeliveryOrder)
        .options(selectinload(DeliveryOrder.items).selectinload(DeliveryOrderItem.product))
        .where(
            and_(
                DeliveryOrder.customer_id == preview_data.customer_id,
                DeliveryOrder.status == "confirmed",
                DeliveryOrder.order_date >= preview_data.period_start,
                DeliveryOrder.order_date <= preview_data.period_end
            )
        )
        .order_by(DeliveryOrder.order_date, DeliveryOrder.order_no)
    )
    delivery_orders = result.scalars().all()

    # 计算本期金额
    current_amount = sum(order.total_amount for order in delivery_orders)
    total_receivable = opening_balance + current_amount

    return StatementPreviewResponse(
        customer_id=preview_data.customer_id,
        customer_name=customer.name,
        period_start=preview_data.period_start,
        period_end=preview_data.period_end,
        opening_balance=opening_balance,
        items=[
            {
                "id": order.id,
                "delivery_order_id": order.id,
                "delivery_no": order.order_no,
                "delivery_date": order.order_date,
                "amount": float(order.total_amount)
            }
            for order in delivery_orders
        ],
        current_amount=current_amount,
        total_receivable=total_receivable
    )


@router.post("/{statement_id}/export-excel")
async def export_statement_excel(
    statement_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    导出对账单为 Excel 文件
    """
    # 查询对账单详情
    result = await db.execute(
        select(Statement).where(Statement.id == statement_id)
    )
    statement = result.scalar_one_or_none()

    if not statement:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="对账单不存在"
        )

    # 查询客户信息
    result = await db.execute(
        select(Customer).where(Customer.id == statement.customer_id)
    )
    customer = result.scalar_one_or_none()

    # 查询关联的送货单
    result = await db.execute(
        select(DeliveryOrder)
        .options(selectinload(DeliveryOrder.items).selectinload(DeliveryOrderItem.product))
        .where(
            and_(
                DeliveryOrder.statement_id == statement.id,
                DeliveryOrder.status == "reconciled",
            )
        )
        .order_by(DeliveryOrder.order_date, DeliveryOrder.order_no)
    )
    delivery_orders = result.scalars().all()

    # 使用 Excel 服务生成文件
    from app.services.excel_service import ExcelService
    excel_service = ExcelService()

    statement_data = {
        "statement": statement,
        "customer": customer,
        "delivery_orders": delivery_orders
    }

    excel_bytes = excel_service.export_statement_excel(statement_data)

    # 生成文件名
    filename = f"对账单_{statement.statement_no}_{customer.name if customer else '未知客户'}.xlsx"

    # 返回文件响应
    from fastapi.responses import StreamingResponse
    import io

    return StreamingResponse(
        io.BytesIO(excel_bytes),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": f"attachment; filename={filename.encode('utf-8').decode('latin-1')}"
        }
    )
