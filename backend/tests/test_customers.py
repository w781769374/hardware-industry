# -*- coding: utf-8 -*-
"""
客户API测试模块
"""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import Customer
from app.schemas.customer import CustomerCreate


@pytest.mark.asyncio
async def test_create_customer(client: AsyncClient, db_session: AsyncSession):
    """测试创建客户"""
    customer_data = {
        "name": "测试客户",
        "code": "TEST001",
        "contact_person": "张三",
        "phone": "13800138000",
        "address": "测试地址",
        "tax_number": "123456789012345",
        "is_active": True,
    }

    response = await client.post("/api/customers", json=customer_data)

    assert response.status_code == 201
    data = response.json()
    assert data["name"] == customer_data["name"]
    assert data["code"] == customer_data["code"]
    assert data["contact_person"] == customer_data["contact_person"]
    assert "id" in data
    assert "created_at" in data


@pytest.mark.asyncio
async def test_get_customer_list(client: AsyncClient, db_session: AsyncSession):
    """测试获取客户列表"""
    # 先创建一些测试数据
    test_customers = [
        Customer(
            name="客户A", code="CUST001", contact_person="李四", phone="13900139000"
        ),
        Customer(
            name="客户B", code="CUST002", contact_person="王五", phone="13700137000"
        ),
        Customer(
            name="测试客户C", code="CUST003", contact_person="赵六", phone="13600136000"
        ),
    ]

    for customer in test_customers:
        db_session.add(customer)
    await db_session.commit()

    # 测试获取列表
    response = await client.get("/api/customers")

    assert response.status_code == 200
    data = response.json()
    assert "data" in data
    assert "total" in data
    assert data["total"] >= 3
    assert len(data["data"]) > 0


@pytest.mark.asyncio
async def test_get_customer_by_id(client: AsyncClient, db_session: AsyncSession):
    """测试根据ID获取客户"""
    # 创建测试客户
    customer = Customer(
        name="测试客户",
        code="TEST002",
        contact_person="测试联系人",
        phone="13500135000",
    )
    db_session.add(customer)
    await db_session.commit()
    await db_session.refresh(customer)

    # 测试获取客户
    response = await client.get(f"/api/customers/{customer.id}")

    assert response.status_code == 200
    data = response.json()
    assert data["id"] == customer.id
    assert data["name"] == customer.name
    assert data["code"] == customer.code


@pytest.mark.asyncio
async def test_update_customer(client: AsyncClient, db_session: AsyncSession):
    """测试更新客户"""
    # 创建测试客户
    customer = Customer(
        name="原始客户",
        code="TEST003",
        contact_person="原始联系人",
        phone="13400134000",
    )
    db_session.add(customer)
    await db_session.commit()
    await db_session.refresh(customer)

    # 更新客户信息
    update_data = {
        "name": "更新后的客户",
        "contact_person": "更新后的联系人",
        "phone": "13300133000",
    }

    response = await client.put(f"/api/customers/{customer.id}", json=update_data)

    assert response.status_code == 200
    data = response.json()
    assert data["name"] == update_data["name"]
    assert data["contact_person"] == update_data["contact_person"]
    assert data["phone"] == update_data["phone"]


@pytest.mark.asyncio
async def test_delete_customer(client: AsyncClient, db_session: AsyncSession):
    """测试删除客户"""
    # 创建测试客户
    customer = Customer(
        name="待删除客户",
        code="TEST004",
        contact_person="待删除联系人",
        phone="13200132000",
    )
    db_session.add(customer)
    await db_session.commit()
    await db_session.refresh(customer)

    # 删除客户
    response = await client.delete(f"/api/customers/{customer.id}")

    assert response.status_code == 204

    # 验证客户已被删除
    response = await client.get(f"/api/customers/{customer.id}")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_search_customers_simple(client: AsyncClient, db_session: AsyncSession):
    """测试简单搜索客户"""
    # 创建测试客户
    customers = [
        Customer(
            name="阿里巴巴", code="ALIBABA", contact_person="马云", phone="13100131000"
        ),
        Customer(
            name="腾讯科技",
            code="TENCENT",
            contact_person="马化腾",
            phone="13000130000",
        ),
        Customer(
            name="百度公司", code="BAIDU", contact_person="李彦宏", phone="12900129000"
        ),
    ]

    for customer in customers:
        db_session.add(customer)
    await db_session.commit()

    # 测试搜索
    response = await client.get("/api/customers/search/simple?keyword=阿里")

    assert response.status_code == 200
    data = response.json()
    assert len(data) > 0
    assert any("阿里巴巴" in customer["name"] for customer in data)


@pytest.mark.asyncio
async def test_create_customer_duplicate_code(
    client: AsyncClient, db_session: AsyncSession
):
    """测试创建重复编码的客户"""
    # 先创建一个客户
    customer_data = {
        "name": "第一个客户",
        "code": "DUPLICATE001",
        "contact_person": "联系人1",
        "phone": "12800128000",
    }

    response = await client.post("/api/customers", json=customer_data)
    assert response.status_code == 201

    # 尝试创建相同编码的客户
    duplicate_data = customer_data.copy()
    duplicate_data["name"] = "第二个客户"
    duplicate_data["contact_person"] = "联系人2"

    response = await client.post("/api/customers", json=duplicate_data)

    assert response.status_code == 400
    assert "已存在" in response.json()["detail"]


@pytest.mark.asyncio
async def test_get_nonexistent_customer(client: AsyncClient, db_session: AsyncSession):
    """测试获取不存在的客户"""
    response = await client.get("/api/customers/99999")

    assert response.status_code == 404
    assert "不存在" in response.json()["detail"]


@pytest.mark.asyncio
async def test_delete_customer_with_orders(
    client: AsyncClient, db_session: AsyncSession
):
    """测试删除有关联订单的客户"""
    # 创建测试客户
    customer = Customer(
        name="有订单客户",
        code="ORDER_CUST",
        contact_person="订单联系人",
        phone="12700127000",
    )
    db_session.add(customer)
    await db_session.commit()
    await db_session.refresh(customer)

    # 这里应该创建一个送货单，但目前测试环境还没有送货单模型
    # 所以先测试删除功能，后续添加送货单测试

    response = await client.delete(f"/api/customers/{customer.id}")

    # 如果没有关联订单，应该可以删除
    assert response.status_code == 204
