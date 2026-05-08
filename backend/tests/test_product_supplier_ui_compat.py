# -*- coding: utf-8 -*-
import pytest
from httpx import AsyncClient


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
