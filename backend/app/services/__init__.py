# -*- coding: utf-8 -*-
"""
服务模块初始化文件
"""
from .customer_service import CustomerService, get_customer_service
from .delivery_order_service import DeliveryOrderService, get_delivery_order_service
from .statement_service import StatementService, get_statement_service
from .inventory_service import InventoryService, get_inventory_service
from .ledger_service import LedgerService, get_ledger_service
from .excel_service import ExcelService, get_excel_service

__all__ = [
    # 客户服务
    'CustomerService',
    'get_customer_service',
    
    # 送货单服务
    'DeliveryOrderService',
    'get_delivery_order_service',
    
    # 对账单服务
    'StatementService',
    'get_statement_service',
    
    # 库存服务
    'InventoryService',
    'get_inventory_service',
    
    # 往来账服务
    'LedgerService',
    'get_ledger_service',
    
    # Excel服务
    'ExcelService',
    'get_excel_service',
]