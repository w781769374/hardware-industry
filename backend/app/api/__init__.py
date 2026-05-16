from fastapi import APIRouter

from app.api import (
    customers,
    delivery_orders,
    inventory,
    ledger,
    products,
    statements,
    suppliers,
)

api_router = APIRouter()

api_router.include_router(customers.router, prefix="/customers", tags=["客户"])
api_router.include_router(suppliers.router, prefix="/suppliers", tags=["供应商"])
api_router.include_router(products.router, prefix="/products", tags=["产品"])
api_router.include_router(inventory.router, prefix="/inventory", tags=["库存"])
api_router.include_router(
    delivery_orders.router, prefix="/delivery-orders", tags=["送货单"]
)
api_router.include_router(statements.router, prefix="/statements", tags=["对账单"])
api_router.include_router(ledger.router, prefix="/ledger", tags=["台账"])
