# -*- coding: utf-8 -*-
"""
对账单API测试模块
"""
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime, timedelta
from decimal import Decimal

from app.models.models import Customer, Product, DeliveryOrder, DeliveryOrderItem, Statement


@pytest.mark.asyncio
async def test_create_statement(client: AsyncClient, db_session: AsyncSession):
    """测试创建对账单"""
    # 创建测试客户
    customer = Customer(name="测试客户", code="TEST_CUST", contact_person="张三", phone="13800138000")
    db_session.add(customer)
    await db_session.commit()
    await db_session.refresh(customer)

    order = DeliveryOrder(
        order_no="TEST_STMT_CREATE_ORDER",
        customer_id=customer.id,
        order_date=datetime.now() - timedelta(days=1),
        status="confirmed",
        total_amount=100,
    )
    db_session.add(order)
    await db_session.commit()
    await db_session.refresh(order)
    
    # 创建测试期间
    period_start = datetime.now() - timedelta(days=30)
    period_end = datetime.now()
    
    statement_data = {
        "customer_id": customer.id,
        "period_start": period_start.isoformat(),
        "period_end": period_end.isoformat(),
        "remark": "测试对账单",
        "delivery_order_ids": [order.id],
    }
    
    response = await client.post("/api/statements", json=statement_data)
    
    assert response.status_code == 201
    data = response.json()
    assert data["customer_id"] == customer.id
    assert data["status"] == "draft"
    assert "statement_no" in data
    assert "total_amount" in data


@pytest.mark.asyncio
async def test_get_statement_list(client: AsyncClient, db_session: AsyncSession):
    """测试获取对账单列表"""
    # 创建测试客户
    customer = Customer(name="测试客户2", code="TEST_CUST2", contact_person="李四", phone="13900139000")
    db_session.add(customer)
    await db_session.commit()
    await db_session.refresh(customer)
    
    # 创建测试对账单
    for i in range(3):
        statement = Statement(
            statement_no=f"TEST_STMT_{i+1}",
            customer_id=customer.id,
            period_start=datetime.now() - timedelta(days=30),
            period_end=datetime.now(),
            total_amount=1000.00 * (i + 1),
            status="draft"
        )
        db_session.add(statement)
    
    await db_session.commit()
    
    # 测试获取列表
    response = await client.get("/api/statements")
    
    assert response.status_code == 200
    data = response.json()
    assert "data" in data
    assert "total" in data
    assert data["total"] >= 3


@pytest.mark.asyncio
async def test_get_statement_by_id(client: AsyncClient, db_session: AsyncSession):
    """测试根据ID获取对账单"""
    # 创建测试客户和对账单
    customer = Customer(name="测试客户3", code="TEST_CUST3", contact_person="王五", phone="13700137000")
    db_session.add(customer)
    await db_session.commit()
    await db_session.refresh(customer)
    
    statement = Statement(
        statement_no="TEST_STMT_DETAIL",
        customer_id=customer.id,
        period_start=datetime.now() - timedelta(days=30),
        period_end=datetime.now(),
        total_amount=2000.00,
        status="draft"
    )
    db_session.add(statement)
    await db_session.commit()
    await db_session.refresh(statement)
    
    # 测试获取对账单
    response = await client.get(f"/api/statements/{statement.id}")
    
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == statement.id
    assert data["statement_no"] == statement.statement_no
    assert data["customer_id"] == customer.id


@pytest.mark.asyncio
async def test_update_statement(client: AsyncClient, db_session: AsyncSession):
    """测试更新对账单"""
    # 创建测试客户和对账单
    customer = Customer(name="测试客户4", code="TEST_CUST4", contact_person="赵六", phone="13600136000")
    db_session.add(customer)
    await db_session.commit()
    await db_session.refresh(customer)
    
    statement = Statement(
        statement_no="TEST_STMT_UPDATE",
        customer_id=customer.id,
        period_start=datetime.now() - timedelta(days=30),
        period_end=datetime.now(),
        total_amount=1500.00,
        status="draft",
        remark="原始备注"
    )
    db_session.add(statement)
    await db_session.commit()
    await db_session.refresh(statement)
    
    # 更新对账单
    update_data = {
        "remark": "更新后的备注"
    }
    
    response = await client.put(f"/api/statements/{statement.id}", json=update_data)
    
    assert response.status_code == 200
    data = response.json()
    assert data["remark"] == update_data["remark"]


@pytest.mark.asyncio
async def test_delete_statement(client: AsyncClient, db_session: AsyncSession):
    """测试删除对账单"""
    # 创建测试客户和对账单
    customer = Customer(name="测试客户5", code="TEST_CUST5", contact_person="钱七", phone="13500135000")
    db_session.add(customer)
    await db_session.commit()
    await db_session.refresh(customer)
    
    statement = Statement(
        statement_no="TEST_STMT_DELETE",
        customer_id=customer.id,
        period_start=datetime.now() - timedelta(days=30),
        period_end=datetime.now(),
        total_amount=1800.00,
        status="draft"
    )
    db_session.add(statement)
    await db_session.commit()
    await db_session.refresh(statement)
    
    # 删除对账单
    response = await client.delete(f"/api/statements/{statement.id}")
    
    assert response.status_code == 204
    
    # 验证对账单已被删除
    response = await client.get(f"/api/statements/{statement.id}")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_confirm_statement(client: AsyncClient, db_session: AsyncSession):
    """测试确认对账单"""
    # 创建测试客户和对账单
    customer = Customer(name="测试客户6", code="TEST_CUST6", contact_person="孙八", phone="13400134000")
    db_session.add(customer)
    await db_session.commit()
    await db_session.refresh(customer)
    
    statement = Statement(
        statement_no="TEST_STMT_CONFIRM",
        customer_id=customer.id,
        period_start=datetime.now() - timedelta(days=30),
        period_end=datetime.now(),
        total_amount=2200.00,
        status="draft"
    )
    db_session.add(statement)
    await db_session.commit()
    await db_session.refresh(statement)
    
    # 确认对账单
    response = await client.post(f"/api/statements/{statement.id}/confirm")
    
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "confirmed"
    assert data["confirmed_at"] is not None


@pytest.mark.asyncio
async def test_mark_statement_paid(client: AsyncClient, db_session: AsyncSession):
    """测试标记对账单为已付款"""
    # 创建测试客户和对账单
    customer = Customer(name="测试客户7", code="TEST_CUST7", contact_person="周九", phone="13300133000")
    db_session.add(customer)
    await db_session.commit()
    await db_session.refresh(customer)
    
    statement = Statement(
        statement_no="TEST_STMT_PAID",
        customer_id=customer.id,
        period_start=datetime.now() - timedelta(days=30),
        period_end=datetime.now(),
        total_amount=2500.00,
        status="confirmed"
    )
    db_session.add(statement)
    await db_session.commit()
    await db_session.refresh(statement)
    
    # 标记为已付款
    response = await client.post(f"/api/statements/{statement.id}/paid")
    
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "paid"


@pytest.mark.asyncio
async def test_get_customer_statements(client: AsyncClient, db_session: AsyncSession):
    """测试获取客户的对账单列表"""
    # 创建测试客户
    customer = Customer(name="测试客户8", code="TEST_CUST8", contact_person="吴十", phone="13200132000")
    db_session.add(customer)
    await db_session.commit()
    await db_session.refresh(customer)
    
    # 创建多个对账单
    for i in range(2):
        statement = Statement(
            statement_no=f"CUST_STMT_{i+1}",
            customer_id=customer.id,
            period_start=datetime.now() - timedelta(days=30),
            period_end=datetime.now(),
            total_amount=3000.00 * (i + 1),
            status="draft"
        )
        db_session.add(statement)
    
    await db_session.commit()
    
    # 测试获取客户的对账单
    response = await client.get(f"/api/statements/customer/{customer.id}")
    
    assert response.status_code == 200
    data = response.json()
    assert "data" in data
    assert len(data["data"]) >= 2
    assert all(statement["customer_id"] == customer.id for statement in data["data"])


@pytest.mark.asyncio
async def test_preview_statement(client: AsyncClient, db_session: AsyncSession):
    """测试预览对账单"""
    # 创建测试客户
    customer = Customer(name="测试客户9", code="TEST_CUST9", contact_person="郑十一", phone="13100131000")
    db_session.add(customer)
    await db_session.commit()
    await db_session.refresh(customer)
    
    # 测试预览对账单
    period_start = datetime.now() - timedelta(days=30)
    period_end = datetime.now()
    
    preview_data = {
        "customer_id": customer.id,
        "period_start": period_start.isoformat(),
        "period_end": period_end.isoformat()
    }
    
    response = await client.post("/api/statements/preview", json=preview_data)
    
    # 由于没有送货单，应该会返回错误
    assert response.status_code == 400
    assert "没有送货单" in response.json()["detail"]


@pytest.mark.asyncio
async def test_create_statement_invalid_period(client: AsyncClient, db_session: AsyncSession):
    """测试创建对账单时期间无效"""
    # 创建测试客户
    customer = Customer(name="测试客户10", code="TEST_CUST10", contact_person="王十二", phone="13000130000")
    db_session.add(customer)
    await db_session.commit()
    await db_session.refresh(customer)
    
    # 创建对账单数据，结束日期早于开始日期
    period_start = datetime.now()
    period_end = datetime.now() - timedelta(days=30)
    
    statement_data = {
        "customer_id": customer.id,
        "period_start": period_start.isoformat(),
        "period_end": period_end.isoformat(),
        "remark": "测试无效期间"
    }
    
    response = await client.post("/api/statements", json=statement_data)
    
    assert response.status_code == 400
    assert "不能早于开始日期" in response.json()["detail"]


@pytest.mark.asyncio
async def test_update_confirmed_statement(client: AsyncClient, db_session: AsyncSession):
    """测试更新已确认的对账单"""
    # 创建测试客户和对账单
    customer = Customer(name="测试客户11", code="TEST_CUST11", contact_person="李十三", phone="12900129000")
    db_session.add(customer)
    await db_session.commit()
    await db_session.refresh(customer)
    
    statement = Statement(
        statement_no="TEST_STMT_CONFIRMED_UPDATE",
        customer_id=customer.id,
        period_start=datetime.now() - timedelta(days=30),
        period_end=datetime.now(),
        total_amount=3500.00,
        status="confirmed"
    )
    db_session.add(statement)
    await db_session.commit()
    await db_session.refresh(statement)
    
    # 尝试更新已确认的对账单的关键信息
    update_data = {
        "period_start": (datetime.now() - timedelta(days=60)).isoformat()
    }
    
    response = await client.put(f"/api/statements/{statement.id}", json=update_data)
    
    assert response.status_code == 400
    assert "不能修改关键信息" in response.json()["detail"]


@pytest.mark.asyncio
async def test_get_nonexistent_statement(client: AsyncClient, db_session: AsyncSession):
    """测试获取不存在的对账单"""
    response = await client.get("/api/statements/99999")
    
    assert response.status_code == 404
    assert "不存在" in response.json()["detail"]


@pytest.mark.asyncio
async def test_delete_confirmed_statement(client: AsyncClient, db_session: AsyncSession):
    """测试删除已确认的对账单"""
    # 创建测试客户和对账单
    customer = Customer(name="测试客户12", code="TEST_CUST12", contact_person="王十四", phone="12800128000")
    db_session.add(customer)
    await db_session.commit()
    await db_session.refresh(customer)
    
    statement = Statement(
        statement_no="TEST_STMT_CONFIRMED_DELETE",
        customer_id=customer.id,
        period_start=datetime.now() - timedelta(days=30),
        period_end=datetime.now(),
        total_amount=4000.00,
        status="confirmed"
    )
    db_session.add(statement)
    await db_session.commit()
    await db_session.refresh(statement)
    
    # 尝试删除已确认的对账单
    response = await client.delete(f"/api/statements/{statement.id}")
    
    assert response.status_code == 400
    assert "不能删除" in response.json()["detail"]


@pytest.mark.asyncio
async def test_confirm_nonexistent_statement(client: AsyncClient, db_session: AsyncSession):
    """测试确认不存在的对账单"""
    response = await client.post("/api/statements/99999/confirm")
    
    assert response.status_code == 404
    assert "不存在" in response.json()["detail"]


@pytest.mark.asyncio
async def test_mark_nonexistent_statement_paid(client: AsyncClient, db_session: AsyncSession):
    """测试标记不存在的对账单为已付款"""
    response = await client.post("/api/statements/99999/paid")
    
    assert response.status_code == 404
    assert "不存在" in response.json()["detail"]


@pytest.mark.asyncio
async def test_get_customer_statements_nonexistent_customer(client: AsyncClient, db_session: AsyncSession):
    """测试获取不存在客户的对账单"""
    response = await client.get("/api/statements/customer/99999")
    
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 0
    assert len(data["data"]) == 0


@pytest.mark.asyncio
async def test_create_statement_uses_selected_confirmed_orders_and_marks_them_reconciled(
    client: AsyncClient,
    db_session: AsyncSession,
):
    customer = Customer(name="Statement Customer", code="STMT-CUST")
    product = Product(
        name="Statement Product",
        product_code="STMT-PROD",
        specification="M3",
        customer=customer,
        unit="pcs",
        selling_price=2,
    )
    db_session.add_all([customer, product])
    await db_session.commit()
    await db_session.refresh(customer)
    await db_session.refresh(product)

    selected_order = DeliveryOrder(
        order_no="STMT-ORDER-SELECTED",
        customer_id=customer.id,
        order_date=datetime(2026, 5, 1),
        status="confirmed",
        total_amount=20,
    )
    unselected_order = DeliveryOrder(
        order_no="STMT-ORDER-UNSELECTED",
        customer_id=customer.id,
        order_date=datetime(2026, 5, 2),
        status="confirmed",
        total_amount=30,
    )
    db_session.add_all([selected_order, unselected_order])
    await db_session.flush()
    db_session.add(
        DeliveryOrderItem(
            delivery_order_id=selected_order.id,
            product_id=product.id,
            quantity=10,
            unit_price=2,
            amount=20,
        )
    )
    await db_session.commit()
    await db_session.refresh(selected_order)
    await db_session.refresh(unselected_order)

    response = await client.post(
        "/api/statements",
        json={
            "customer_id": customer.id,
            "period_start": "2026-05-01",
            "period_end": "2026-05-31",
            "delivery_order_ids": [selected_order.id],
        },
    )

    assert response.status_code == 201
    data = response.json()
    assert Decimal(str(data["current_amount"])) == Decimal("20.00")
    assert Decimal(str(data["total_receivable"])) == Decimal("20.00")
    assert Decimal(str(data["opening_balance"])) == Decimal("0.00")
    assert data["delivery_count"] == 1

    await db_session.refresh(selected_order)
    await db_session.refresh(unselected_order)
    assert selected_order.status == "reconciled"
    assert unselected_order.status == "confirmed"

    pending_response = await client.get(
        f"/api/delivery-orders?customer_id={customer.id}&status=confirmed&page_size=100"
    )
    assert pending_response.status_code == 200
    pending_order_nos = [order["order_no"] for order in pending_response.json()["data"]]
    assert "STMT-ORDER-SELECTED" not in pending_order_nos
    assert "STMT-ORDER-UNSELECTED" in pending_order_nos


@pytest.mark.asyncio
async def test_statement_detail_only_includes_orders_selected_for_that_statement(
    client: AsyncClient,
    db_session: AsyncSession,
):
    customer = Customer(name="Statement Detail Customer", code="STMT-DETAIL-CUST")
    product = Product(
        name="Statement Detail Product",
        product_code="STMT-DETAIL-PROD",
        customer=customer,
        unit="pcs",
        selling_price=10,
    )
    db_session.add_all([customer, product])
    await db_session.commit()
    await db_session.refresh(customer)
    await db_session.refresh(product)

    first_order = DeliveryOrder(
        order_no="STMT-DETAIL-ORDER-1",
        customer_id=customer.id,
        order_date=datetime(2026, 5, 1),
        status="confirmed",
        total_amount=10,
    )
    second_order = DeliveryOrder(
        order_no="STMT-DETAIL-ORDER-2",
        customer_id=customer.id,
        order_date=datetime(2026, 5, 2),
        status="confirmed",
        total_amount=20,
    )
    db_session.add_all([first_order, second_order])
    await db_session.flush()
    db_session.add_all(
        [
            DeliveryOrderItem(
                delivery_order_id=first_order.id,
                product_id=product.id,
                quantity=1,
                unit_price=10,
                amount=10,
            ),
            DeliveryOrderItem(
                delivery_order_id=second_order.id,
                product_id=product.id,
                quantity=2,
                unit_price=10,
                amount=20,
            ),
        ]
    )
    await db_session.commit()
    await db_session.refresh(first_order)
    await db_session.refresh(second_order)

    first_statement_response = await client.post(
        "/api/statements",
        json={
            "customer_id": customer.id,
            "period_start": "2026-05-01",
            "period_end": "2026-05-31",
            "delivery_order_ids": [first_order.id],
        },
    )
    assert first_statement_response.status_code == 201

    second_statement_response = await client.post(
        "/api/statements",
        json={
            "customer_id": customer.id,
            "period_start": "2026-05-01",
            "period_end": "2026-05-31",
            "delivery_order_ids": [second_order.id],
        },
    )
    assert second_statement_response.status_code == 201

    detail_response = await client.get(
        f"/api/statements/{first_statement_response.json()['id']}"
    )

    assert detail_response.status_code == 200
    item_order_nos = [item["delivery_no"] for item in detail_response.json()["items"]]
    assert item_order_nos == ["STMT-DETAIL-ORDER-1"]


@pytest.mark.asyncio
async def test_delete_draft_statement_releases_selected_delivery_orders(
    client: AsyncClient,
    db_session: AsyncSession,
):
    customer = Customer(name="Statement Delete Customer", code="STMT-DELETE-CUST")
    product = Product(
        name="Statement Delete Product",
        product_code="STMT-DELETE-PROD",
        customer=customer,
        unit="pcs",
        selling_price=10,
    )
    db_session.add_all([customer, product])
    await db_session.commit()
    await db_session.refresh(customer)
    await db_session.refresh(product)

    order = DeliveryOrder(
        order_no="STMT-DELETE-ORDER",
        customer_id=customer.id,
        order_date=datetime(2026, 5, 1),
        status="confirmed",
        total_amount=10,
    )
    db_session.add(order)
    await db_session.flush()
    db_session.add(
        DeliveryOrderItem(
            delivery_order_id=order.id,
            product_id=product.id,
            quantity=1,
            unit_price=10,
            amount=10,
        )
    )
    await db_session.commit()
    await db_session.refresh(order)

    create_response = await client.post(
        "/api/statements",
        json={
            "customer_id": customer.id,
            "period_start": "2026-05-01",
            "period_end": "2026-05-31",
            "delivery_order_ids": [order.id],
        },
    )
    assert create_response.status_code == 201
    await db_session.refresh(order)
    assert order.status == "reconciled"

    delete_response = await client.delete(
        f"/api/statements/{create_response.json()['id']}"
    )

    assert delete_response.status_code == 204
    await db_session.refresh(order)
    assert order.status == "confirmed"
    assert order.statement_id is None


@pytest.mark.asyncio
async def test_statement_export_excel_matches_monthly_statement_layout(
    client: AsyncClient,
    db_session: AsyncSession,
):
    from io import BytesIO
    from openpyxl import load_workbook

    customer = Customer(name="讯宝电子/谢总", code="XB", contact_person="CC/财务")
    product = Product(
        name="大件 33*13.8*1.8mm 枪黑色",
        product_code="AE0003-01",
        specification="HYphen",
        customer=customer,
        unit="pcs",
        selling_price=0.82,
    )
    db_session.add_all([customer, product])
    await db_session.commit()
    await db_session.refresh(customer)
    await db_session.refresh(product)

    order = DeliveryOrder(
        order_no="20251203002",
        customer_id=customer.id,
        order_date=datetime(2025, 12, 3),
        status="confirmed",
        total_amount=2460,
    )
    db_session.add(order)
    await db_session.flush()
    db_session.add(
        DeliveryOrderItem(
            delivery_order_id=order.id,
            product_id=product.id,
            quantity=3000,
            unit_price=0.82,
            amount=2460,
            remark="微信口头单",
        )
    )
    await db_session.commit()
    await db_session.refresh(order)

    create_response = await client.post(
        "/api/statements",
        json={
            "customer_id": customer.id,
            "period_start": "2025-12-01",
            "period_end": "2025-12-31",
            "delivery_order_ids": [order.id],
        },
    )
    assert create_response.status_code == 201
    statement_id = create_response.json()["id"]

    export_response = await client.post(f"/api/statements/{statement_id}/export-excel")

    assert export_response.status_code == 200
    workbook = load_workbook(BytesIO(export_response.content))
    sheet = workbook.active
    values = [cell.value for row in sheet.iter_rows() for cell in row]
    assert sheet["F7"].value == 3000
    assert isinstance(sheet["F7"].value, int)
    assert sheet["F7"].number_format == "General"
    assert sheet["A1"].font.bold is True
    assert sheet["A6"].font.bold is True
    assert sheet["G9"].font.bold is True
    assert sheet["A12"].font.bold is True
    assert str(sheet.page_setup.paperSize) == sheet.PAPERSIZE_A4
    assert sheet.page_setup.orientation == "landscape"
    assert sheet.page_setup.fitToWidth == 1
    assert sheet.sheet_properties.pageSetUpPr.fitToPage is True
    assert sheet.print_area == "'对账单'!$A$1:$I$12"
    assert "东莞市文灿精密五金制品有限公司" in values
    assert "2025-12月份对账单" in values
    assert "TO： 讯宝电子/谢总" in values
    assert any(value and "AE0003-01" in str(value) for value in values)
    assert any(value and "大件 33*13.8*1.8mm" in str(value) for value in values)
    assert "总金额" in values
    assert "期初欠款" not in values
