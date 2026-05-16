# -*- coding: utf-8 -*-
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import Customer


@pytest.mark.asyncio
async def test_create_product_accepts_current_frontend_payload(client: AsyncClient):
    product_data = {
        "code": "UI-PROD-001",
        "name": "UI product",
        "category": "hardware",
        "specification": "M8",
        "unit": "pcs",
        "unit_price": 12.5,
        "cost_price": 8.2,
        "remarks": "created from product dialog",
    }

    response = await client.post("/api/products", json=product_data)

    assert response.status_code == 201
    data = response.json()
    assert data["product_code"] == product_data["code"]
    assert float(data["selling_price"]) == product_data["unit_price"]
    assert float(data["purchase_price"]) == product_data["cost_price"]


@pytest.mark.asyncio
async def test_create_supplier_accepts_current_frontend_payload(client: AsyncClient):
    supplier_data = {
        "name": "UI supplier",
        "contact": "Alice",
        "phone": "13800138000",
        "address": "No. 1 Test Road",
        "email": "supplier@example.com",
        "tax_id": "TAX-001",
        "bank_info": "Test Bank 123456",
        "remarks": "created from supplier dialog",
    }

    response = await client.post("/api/suppliers", json=supplier_data)

    assert response.status_code == 201
    data = response.json()
    assert data["contact_person"] == supplier_data["contact"]
    assert data["phone"] == supplier_data["phone"]
    assert data["address"] == supplier_data["address"]


@pytest.mark.asyncio
async def test_product_can_bind_customer_and_auto_generate_code(
    client: AsyncClient,
    db_session: AsyncSession,
):
    customer = Customer(name="Bound Customer", code="BOUND-CUST")
    db_session.add(customer)
    await db_session.commit()
    await db_session.refresh(customer)

    response = await client.post(
        "/api/products",
        json={
            "name": "Customer product",
            "customer_id": customer.id,
            "unit": "pcs",
            "unit_price": 18.5,
        },
    )

    assert response.status_code == 201
    data = response.json()
    assert data["customer_id"] == customer.id
    assert data["product_code"].startswith("P")
    assert len(data["product_code"]) == 13


@pytest.mark.asyncio
async def test_products_can_be_filtered_by_customer(
    client: AsyncClient,
    db_session: AsyncSession,
):
    customer_a = Customer(name="Customer A", code="CUST-A")
    customer_b = Customer(name="Customer B", code="CUST-B")
    db_session.add_all([customer_a, customer_b])
    await db_session.commit()
    await db_session.refresh(customer_a)
    await db_session.refresh(customer_b)

    create_a = await client.post(
        "/api/products",
        json={
            "code": "MANUAL-A",
            "name": "Product A",
            "customer_id": customer_a.id,
            "unit": "pcs",
            "unit_price": 10,
        },
    )
    create_b = await client.post(
        "/api/products",
        json={
            "code": "MANUAL-B",
            "name": "Product B",
            "customer_id": customer_b.id,
            "unit": "pcs",
            "unit_price": 12,
        },
    )
    assert create_a.status_code == 201
    assert create_b.status_code == 201

    response = await client.get(
        f"/api/products?customer_id={customer_a.id}&page_size=100"
    )

    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1
    assert data["data"][0]["product_code"] == "MANUAL-A"
    assert data["data"][0]["customer_id"] == customer_a.id
