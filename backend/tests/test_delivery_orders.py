# -*- coding: utf-8 -*-
"""
送货单API测试模块
"""
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime, date

from app.models.models import Customer, Product, DeliveryOrder, DeliveryOrderItem, Inventory
from app.schemas.delivery_order import DeliveryOrderCreate, DeliveryOrderItemCreate


@pytest.mark.asyncio
async def test_create_delivery_order(client: AsyncClient, db_session: AsyncSession):
    """测试创建送货单"""
    # 先创建测试客户和产品
    customer = Customer(name="测试客户", code="TEST_CUST", contact_person="张三", phone="13800138000")
    product = Product(name="测试产品", category="测试分类", unit="件", selling_price=100.00)
    
    db_session.add(customer)
    db_session.add(product)
    await db_session.commit()
    await db_session.refresh(customer)
    await db_session.refresh(product)
    
    # 创建送货单数据
    order_data = {
        "customer_id": customer.id,
        "order_date": date.today().isoformat(),
        "remark": "测试送货单",
        "items": [
            {
                "product_id": product.id,
                "quantity": 10,
                "unit_price": 100.00,
                "remark": "测试产品"
            }
        ]
    }
    
    response = await client.post("/api/delivery-orders", json=order_data)
    
    assert response.status_code == 201
    data = response.json()
    assert data["customer_id"] == customer.id
    assert data["status"] == "draft"
    assert len(data["items"]) == 1
    assert data["total_amount"] == 1000.00
    assert "order_no" in data


@pytest.mark.asyncio
async def test_get_delivery_order_list(client: AsyncClient, db_session: AsyncSession):
    """测试获取送货单列表"""
    # 创建测试数据
    customer = Customer(name="测试客户2", code="TEST_CUST2", contact_person="李四", phone="13900139000")
    product = Product(name="测试产品2", category="测试分类", unit="件", selling_price=200.00)
    
    db_session.add(customer)
    db_session.add(product)
    await db_session.commit()
    await db_session.refresh(customer)
    await db_session.refresh(product)
    
    # 创建多个送货单
    for i in range(3):
        order = DeliveryOrder(
            order_no=f"TEST_ORDER_{i+1}",
            customer_id=customer.id,
            order_date=datetime.now(),
            status="pending",
            total_amount=500.00 * (i + 1)
        )
        db_session.add(order)
    
    await db_session.commit()
    
    # 测试获取列表
    response = await client.get("/api/delivery-orders")
    
    assert response.status_code == 200
    data = response.json()
    assert "data" in data
    assert "total" in data
    assert data["total"] >= 3


@pytest.mark.asyncio
async def test_get_delivery_order_by_id(client: AsyncClient, db_session: AsyncSession):
    """测试根据ID获取送货单"""
    # 创建测试数据
    customer = Customer(name="测试客户3", code="TEST_CUST3", contact_person="王五", phone="13700137000")
    product = Product(name="测试产品3", category="测试分类", unit="件", selling_price=150.00)
    
    db_session.add(customer)
    db_session.add(product)
    await db_session.commit()
    await db_session.refresh(customer)
    await db_session.refresh(product)
    
    order = DeliveryOrder(
        order_no="TEST_ORDER_DETAIL",
        customer_id=customer.id,
        order_date=datetime.now(),
        status="pending",
        total_amount=750.00
    )
    db_session.add(order)
    await db_session.commit()
    await db_session.refresh(order)
    
    # 测试获取送货单
    response = await client.get(f"/api/delivery-orders/{order.id}")
    
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == order.id
    assert data["order_no"] == order.order_no
    assert data["customer_id"] == customer.id


@pytest.mark.asyncio
async def test_update_delivery_order(client: AsyncClient, db_session: AsyncSession):
    """测试更新送货单"""
    # 创建测试数据
    customer = Customer(name="测试客户4", code="TEST_CUST4", contact_person="赵六", phone="13600136000")
    product = Product(name="测试产品4", category="测试分类", unit="件", selling_price=120.00)
    
    db_session.add(customer)
    db_session.add(product)
    await db_session.commit()
    await db_session.refresh(customer)
    await db_session.refresh(product)
    
    order = DeliveryOrder(
        order_no="TEST_ORDER_UPDATE",
        customer_id=customer.id,
        order_date=datetime.now(),
        status="pending",
        total_amount=600.00,
        remark="原始备注"
    )
    db_session.add(order)
    await db_session.commit()
    await db_session.refresh(order)
    
    # 更新送货单
    update_data = {
        "remark": "更新后的备注",
        "delivery_date": date.today().isoformat()
    }
    
    response = await client.put(f"/api/delivery-orders/{order.id}", json=update_data)
    
    assert response.status_code == 200
    data = response.json()
    assert data["remark"] == update_data["remark"]
    assert data["delivery_date"] is not None


@pytest.mark.asyncio
async def test_delete_delivery_order(client: AsyncClient, db_session: AsyncSession):
    """测试删除送货单"""
    # 创建测试数据
    customer = Customer(name="测试客户5", code="TEST_CUST5", contact_person="钱七", phone="13500135000")
    product = Product(name="测试产品5", category="测试分类", unit="件", selling_price=180.00)
    
    db_session.add(customer)
    db_session.add(product)
    await db_session.commit()
    await db_session.refresh(customer)
    await db_session.refresh(product)
    
    order = DeliveryOrder(
        order_no="TEST_ORDER_DELETE",
        customer_id=customer.id,
        order_date=datetime.now(),
        status="pending",
        total_amount=900.00
    )
    db_session.add(order)
    await db_session.commit()
    await db_session.refresh(order)
    
    # 删除送货单
    response = await client.delete(f"/api/delivery-orders/{order.id}")
    
    assert response.status_code == 204
    
    # 验证送货单已被删除
    response = await client.get(f"/api/delivery-orders/{order.id}")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_submit_delivery_order(client: AsyncClient, db_session: AsyncSession):
    """测试旧提交入口直接确认送货单"""
    # 创建测试数据
    customer = Customer(name="测试客户6", code="TEST_CUST6", contact_person="孙八", phone="13400134000")
    product = Product(name="测试产品6", category="测试分类", unit="件", selling_price=200.00)
    
    db_session.add(customer)
    db_session.add(product)
    await db_session.commit()
    await db_session.refresh(customer)
    await db_session.refresh(product)
    
    # 创建送货单
    order_data = {
        "customer_id": customer.id,
        "order_date": date.today().isoformat(),
        "items": [
            {
                "product_id": product.id,
                "quantity": 5,
                "unit_price": 200.00,
                "remark": "测试提交"
            }
        ]
    }
    
    response = await client.post("/api/delivery-orders", json=order_data)
    assert response.status_code == 201
    order_id = response.json()["id"]
    
    # 提交入口现在表示送出，送出后等待最终确认
    response = await client.post(f"/api/delivery-orders/{order_id}/submit")

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "delivered"


@pytest.mark.asyncio
async def test_confirm_delivery_order(client: AsyncClient, db_session: AsyncSession):
    """测试确认送货单"""
    # 创建测试数据
    customer = Customer(name="测试客户7", code="TEST_CUST7", contact_person="周九", phone="13300133000")
    product = Product(name="测试产品7", category="测试分类", unit="件", selling_price=250.00)
    
    db_session.add(customer)
    db_session.add(product)
    await db_session.commit()
    await db_session.refresh(customer)
    await db_session.refresh(product)

    db_session.add(Inventory(product_id=product.id, quantity=10))
    await db_session.commit()
    
    # 创建送货单
    order_data = {
        "customer_id": customer.id,
        "order_date": date.today().isoformat(),
        "items": [
            {
                "product_id": product.id,
                "quantity": 4,
                "unit_price": 250.00,
                "remark": "测试确认"
            }
        ]
    }
    
    response = await client.post("/api/delivery-orders", json=order_data)
    assert response.status_code == 201
    order_id = response.json()["id"]
    
    # 草稿送货单可直接确认
    response = await client.post(f"/api/delivery-orders/{order_id}/confirm")
    
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "confirmed"
    assert data["delivery_date"] is not None


@pytest.mark.asyncio
async def test_confirm_draft_delivery_order_without_submit(client: AsyncClient, db_session: AsyncSession):
    """测试草稿送货单不需要提交审批即可直接确认"""
    customer = Customer(name="免审批客户", code="TEST_CUST_NO_APPROVAL", contact_person="许一", phone="13100000001")
    product = Product(name="免审批产品", category="测试分类", unit="件", selling_price=80.00)

    db_session.add(customer)
    db_session.add(product)
    await db_session.commit()
    await db_session.refresh(customer)
    await db_session.refresh(product)

    db_session.add(Inventory(product_id=product.id, quantity=10))
    await db_session.commit()

    order_data = {
        "customer_id": customer.id,
        "order_date": date.today().isoformat(),
        "items": [
            {
                "product_id": product.id,
                "quantity": 2,
                "unit_price": 80.00,
                "remark": "直接确认"
            }
        ]
    }

    response = await client.post("/api/delivery-orders", json=order_data)
    assert response.status_code == 201
    created_order = response.json()
    assert created_order["status"] == "draft"

    response = await client.post(f"/api/delivery-orders/{created_order['id']}/confirm")

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "confirmed"
    assert data["delivery_date"] is not None


@pytest.mark.asyncio
async def test_confirm_delivery_order_rejects_missing_inventory(
    client: AsyncClient,
    db_session: AsyncSession,
):
    customer = Customer(name="No Inventory Customer", code="NO-INV-CUST")
    product = Product(
        name="No Inventory Product",
        product_code="NO-INV-PROD",
        customer=customer,
        unit="pcs",
        selling_price=10,
    )
    db_session.add_all([customer, product])
    await db_session.commit()
    await db_session.refresh(customer)
    await db_session.refresh(product)

    create_response = await client.post(
        "/api/delivery-orders",
        json={
            "customer_id": customer.id,
            "order_date": date.today().isoformat(),
            "items": [
                {
                    "product_id": product.id,
                    "quantity": 1,
                    "unit_price": 10,
                }
            ],
        },
    )
    assert create_response.status_code == 201

    confirm_response = await client.post(
        f"/api/delivery-orders/{create_response.json()['id']}/confirm"
    )

    assert confirm_response.status_code == 400
    assert "库存" in confirm_response.json()["detail"]


@pytest.mark.asyncio
async def test_cancel_confirmed_delivery_order_restores_inventory(
    client: AsyncClient,
    db_session: AsyncSession,
):
    customer = Customer(name="Cancel Restore Customer", code="CANCEL-RESTORE-CUST")
    product = Product(
        name="Cancel Restore Product",
        product_code="CANCEL-RESTORE-PROD",
        customer=customer,
        unit="pcs",
        selling_price=10,
    )
    db_session.add_all([customer, product])
    await db_session.commit()
    await db_session.refresh(customer)
    await db_session.refresh(product)

    inventory = Inventory(product_id=product.id, quantity=5)
    db_session.add(inventory)
    await db_session.commit()

    create_response = await client.post(
        "/api/delivery-orders",
        json={
            "customer_id": customer.id,
            "order_date": date.today().isoformat(),
            "items": [
                {
                    "product_id": product.id,
                    "quantity": 2,
                    "unit_price": 10,
                }
            ],
        },
    )
    assert create_response.status_code == 201

    confirm_response = await client.post(
        f"/api/delivery-orders/{create_response.json()['id']}/confirm"
    )
    assert confirm_response.status_code == 200
    await db_session.refresh(inventory)
    assert inventory.quantity == 3

    cancel_response = await client.post(
        f"/api/delivery-orders/{create_response.json()['id']}/cancel"
    )

    assert cancel_response.status_code == 200
    await db_session.refresh(inventory)
    assert inventory.quantity == 5


@pytest.mark.asyncio
async def test_cancel_delivery_order(client: AsyncClient, db_session: AsyncSession):
    """测试取消送货单"""
    # 创建测试数据
    customer = Customer(name="测试客户8", code="TEST_CUST8", contact_person="吴十", phone="13200132000")
    product = Product(name="测试产品8", category="测试分类", unit="件", selling_price=300.00)
    
    db_session.add(customer)
    db_session.add(product)
    await db_session.commit()
    await db_session.refresh(customer)
    await db_session.refresh(product)
    
    # 创建送货单
    order_data = {
        "customer_id": customer.id,
        "order_date": date.today().isoformat(),
        "items": [
            {
                "product_id": product.id,
                "quantity": 3,
                "unit_price": 300.00,
                "remark": "测试取消"
            }
        ]
    }
    
    response = await client.post("/api/delivery-orders", json=order_data)
    assert response.status_code == 201
    order_id = response.json()["id"]
    
    # 取消送货单
    response = await client.post(f"/api/delivery-orders/{order_id}/cancel")
    
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "cancelled"


@pytest.mark.asyncio
async def test_get_customer_delivery_orders(client: AsyncClient, db_session: AsyncSession):
    """测试获取客户的送货单列表"""
    # 创建测试数据
    customer = Customer(name="测试客户9", code="TEST_CUST9", contact_person="郑十一", phone="13100131000")
    product = Product(name="测试产品9", category="测试分类", unit="件", selling_price=220.00)
    
    db_session.add(customer)
    db_session.add(product)
    await db_session.commit()
    await db_session.refresh(customer)
    await db_session.refresh(product)
    
    # 创建多个送货单
    for i in range(2):
        order = DeliveryOrder(
            order_no=f"CUST_ORDER_{i+1}",
            customer_id=customer.id,
            order_date=datetime.now(),
            status="pending",
            total_amount=440.00 * (i + 1)
        )
        db_session.add(order)
    
    await db_session.commit()
    
    # 测试获取客户的送货单
    response = await client.get(f"/api/delivery-orders/customer/{customer.id}")
    
    assert response.status_code == 200
    data = response.json()
    assert "data" in data
    assert len(data["data"]) >= 2
    assert all(order["customer_id"] == customer.id for order in data["data"])


@pytest.mark.asyncio
async def test_create_delivery_order_without_items(client: AsyncClient, db_session: AsyncSession):
    """测试创建没有明细项的送货单"""
    customer = Customer(name="测试客户10", code="TEST_CUST10", contact_person="王十二", phone="13000130000")
    db_session.add(customer)
    await db_session.commit()
    await db_session.refresh(customer)
    
    order_data = {
        "customer_id": customer.id,
        "order_date": date.today().isoformat(),
        "items": []
    }
    
    response = await client.post("/api/delivery-orders", json=order_data)
    
    assert response.status_code == 201
    data = response.json()
    assert len(data["items"]) == 0
    assert data["total_amount"] == 0


@pytest.mark.asyncio
async def test_get_nonexistent_delivery_order(client: AsyncClient, db_session: AsyncSession):
    """测试获取不存在的送货单"""
    response = await client.get("/api/delivery-orders/99999")
    
    assert response.status_code == 404
    assert "不存在" in response.json()["detail"]


@pytest.mark.asyncio
async def test_update_nonexistent_delivery_order(client: AsyncClient, db_session: AsyncSession):
    """测试更新不存在的送货单"""
    update_data = {"remark": "更新的备注"}
    
    response = await client.put("/api/delivery-orders/99999", json=update_data)
    
    assert response.status_code == 404
    assert "不存在" in response.json()["detail"]


@pytest.mark.asyncio
async def test_delete_nonexistent_delivery_order(client: AsyncClient, db_session: AsyncSession):
    """测试删除不存在的送货单"""
    response = await client.delete("/api/delivery-orders/99999")
    
    assert response.status_code == 404
    assert "不存在" in response.json()["detail"]


@pytest.mark.asyncio
async def test_submit_nonexistent_delivery_order(client: AsyncClient, db_session: AsyncSession):
    """测试提交不存在的送货单"""
    response = await client.post("/api/delivery-orders/99999/submit")
    
    assert response.status_code == 404
    assert "不存在" in response.json()["detail"]


@pytest.mark.asyncio
async def test_confirm_nonexistent_delivery_order(client: AsyncClient, db_session: AsyncSession):
    """测试确认不存在的送货单"""
    response = await client.post("/api/delivery-orders/99999/confirm")
    
    assert response.status_code == 404
    assert "不存在" in response.json()["detail"]


@pytest.mark.asyncio
async def test_cancel_nonexistent_delivery_order(client: AsyncClient, db_session: AsyncSession):
    """测试取消不存在的送货单"""
    response = await client.post("/api/delivery-orders/99999/cancel")
    
    assert response.status_code == 404
    assert "不存在" in response.json()["detail"]


@pytest.mark.asyncio
async def test_get_customer_delivery_orders_nonexistent_customer(client: AsyncClient, db_session: AsyncSession):
    """测试获取不存在客户的送货单"""
    response = await client.get("/api/delivery-orders/customer/99999")
    
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 0
    assert len(data["data"]) == 0


@pytest.mark.asyncio
async def test_delivery_order_rejects_product_from_another_customer(
    client: AsyncClient,
    db_session: AsyncSession,
):
    customer_a = Customer(name="Delivery Customer A", code="DEL-CUST-A")
    customer_b = Customer(name="Delivery Customer B", code="DEL-CUST-B")
    db_session.add_all([customer_a, customer_b])
    await db_session.commit()
    await db_session.refresh(customer_a)
    await db_session.refresh(customer_b)

    product = Product(
        name="Other customer product",
        product_code="OTHER-CUSTOMER-PRODUCT",
        customer_id=customer_b.id,
        unit="pcs",
        selling_price=30,
    )
    db_session.add(product)
    await db_session.commit()
    await db_session.refresh(product)

    response = await client.post(
        "/api/delivery-orders",
        json={
            "customer_id": customer_a.id,
            "order_date": date.today().isoformat(),
            "items": [
                {
                    "product_id": product.id,
                    "quantity": 1,
                    "unit_price": 30,
                }
            ],
        },
    )

    assert response.status_code == 400
    assert "customer" in response.json()["detail"].lower()


@pytest.mark.asyncio
async def test_delivery_order_status_flow_allows_final_edit_before_confirm(
    client: AsyncClient,
    db_session: AsyncSession,
):
    customer = Customer(name="Status Customer", code="STATUS-CUST")
    product = Product(
        name="Status Product",
        product_code="STATUS-PROD",
        customer=customer,
        unit="pcs",
        selling_price=50,
    )
    db_session.add_all([customer, product])
    await db_session.commit()
    await db_session.refresh(customer)
    await db_session.refresh(product)

    db_session.add(Inventory(product_id=product.id, quantity=10))
    await db_session.commit()

    create_response = await client.post(
        "/api/delivery-orders",
        json={
            "customer_id": customer.id,
            "order_date": date.today().isoformat(),
            "items": [
                {
                    "product_id": product.id,
                    "quantity": 1,
                    "unit_price": 50,
                }
            ],
        },
    )
    assert create_response.status_code == 201
    order = create_response.json()
    assert order["status"] == "draft"

    draft_update = await client.put(
        f"/api/delivery-orders/{order['id']}",
        json={
            "remark": "draft edit",
            "items": [
                {
                    "product_id": product.id,
                    "quantity": 2,
                    "unit_price": 50,
                }
            ],
        },
    )
    assert draft_update.status_code == 200
    assert draft_update.json()["total_amount"] == 100

    send_response = await client.post(f"/api/delivery-orders/{order['id']}/submit")
    assert send_response.status_code == 200
    assert send_response.json()["status"] == "delivered"

    final_update = await client.put(
        f"/api/delivery-orders/{order['id']}",
        json={
            "remark": "final checked",
            "items": [
                {
                    "product_id": product.id,
                    "quantity": 3,
                    "unit_price": 50,
                }
            ],
        },
    )
    assert final_update.status_code == 200
    assert final_update.json()["total_amount"] == 150

    confirm_response = await client.post(f"/api/delivery-orders/{order['id']}/confirm")
    assert confirm_response.status_code == 200
    assert confirm_response.json()["status"] == "confirmed"

    locked_update = await client.put(
        f"/api/delivery-orders/{order['id']}",
        json={"remark": "should not change"},
    )
    assert locked_update.status_code == 400


@pytest.mark.asyncio
async def test_delivery_order_detail_returns_product_snapshot_fields(
    client: AsyncClient,
    db_session: AsyncSession,
):
    customer = Customer(name="Detail Customer", code="DETAIL-CUST")
    product = Product(
        name="Detail Product",
        product_code="DETAIL-PROD",
        specification="M8",
        customer=customer,
        unit="pcs",
        selling_price=12.5,
    )
    db_session.add_all([customer, product])
    await db_session.commit()
    await db_session.refresh(customer)
    await db_session.refresh(product)

    create_response = await client.post(
        "/api/delivery-orders",
        json={
            "customer_id": customer.id,
            "order_date": date.today().isoformat(),
            "items": [
                {
                    "product_id": product.id,
                    "quantity": 2,
                    "unit_price": 12.5,
                }
            ],
        },
    )
    assert create_response.status_code == 201
    order = create_response.json()

    detail_response = await client.get(f"/api/delivery-orders/{order['id']}")

    assert detail_response.status_code == 200
    item = detail_response.json()["items"][0]
    assert item["product"]["product_code"] == "DETAIL-PROD"
    assert item["product"]["name"] == "Detail Product"
    assert item["product"]["specification"] == "M8"
    assert item["product"]["unit"] == "pcs"


@pytest.mark.asyncio
async def test_export_delivered_delivery_order_excel_contains_detail_rows(
    client: AsyncClient,
    db_session: AsyncSession,
):
    from io import BytesIO
    from openpyxl import load_workbook

    customer = Customer(
        name="Export Customer",
        code="EXPORT-CUST",
        contact_person="Lee",
        phone="13800138000",
        address="Factory Road",
    )
    product = Product(
        name="Export Product",
        product_code="EXPORT-PROD",
        specification="M10",
        customer=customer,
        unit="pcs",
        selling_price=8,
    )
    db_session.add_all([customer, product])
    await db_session.commit()
    await db_session.refresh(customer)
    await db_session.refresh(product)

    create_response = await client.post(
        "/api/delivery-orders",
        json={
            "customer_id": customer.id,
            "order_date": date.today().isoformat(),
            "items": [
                {
                    "product_id": product.id,
                    "quantity": 3,
                    "unit_price": 8,
                    "remark": "box",
                }
            ],
        },
    )
    assert create_response.status_code == 201
    order = create_response.json()

    send_response = await client.post(f"/api/delivery-orders/{order['id']}/submit")
    assert send_response.status_code == 200

    export_response = await client.post(f"/api/delivery-orders/{order['id']}/export-excel")

    assert export_response.status_code == 200
    assert export_response.headers["content-type"].startswith(
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    workbook = load_workbook(BytesIO(export_response.content))
    sheet = workbook.active
    values = [cell.value for row in sheet.iter_rows() for cell in row]
    assert "Export Customer" in values
    assert "EXPORT-PROD" in values
    assert any(value and "Export Product" in str(value) for value in values)
    assert any(value and "M10" in str(value) for value in values)
    assert sheet["E7"].value == 3
    assert isinstance(sheet["E7"].value, int)
    assert sheet["E7"].number_format == "General"
    assert sheet["A1"].font.bold is True
    assert sheet["A6"].font.bold is True
    assert sheet["A8"].font.bold is True
    assert sheet["A9"].font.bold is True
    assert str(sheet.page_setup.paperSize) == sheet.PAPERSIZE_A4
    assert sheet.page_setup.orientation == "landscape"
    assert sheet.page_setup.fitToWidth == 1
    assert sheet.sheet_properties.pageSetUpPr.fitToPage is True
    assert sheet.print_area == "'送货单'!$A$1:$K$12"


@pytest.mark.asyncio
async def test_export_reconciled_delivery_order_excel_remains_available(
    client: AsyncClient,
    db_session: AsyncSession,
):
    customer = Customer(name="Reconciled Export Customer", code="RECON-EXPORT")
    product = Product(
        name="Reconciled Export Product",
        product_code="RECON-PROD",
        customer=customer,
        unit="pcs",
        selling_price=5,
    )
    db_session.add_all([customer, product])
    await db_session.commit()
    await db_session.refresh(customer)
    await db_session.refresh(product)

    create_response = await client.post(
        "/api/delivery-orders",
        json={
            "customer_id": customer.id,
            "order_date": date.today().isoformat(),
            "items": [
                {
                    "product_id": product.id,
                    "quantity": 2,
                    "unit_price": 5,
                }
            ],
        },
    )
    assert create_response.status_code == 201
    order_id = create_response.json()["id"]

    order = await db_session.get(DeliveryOrder, order_id)
    order.status = "reconciled"
    await db_session.commit()

    export_response = await client.post(f"/api/delivery-orders/{order_id}/export-excel")

    assert export_response.status_code == 200
    assert export_response.headers["content-type"].startswith(
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
