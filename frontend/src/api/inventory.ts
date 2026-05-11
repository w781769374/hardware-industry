import apiClient from './index'
import type { Inventory, Product, QueryParams, PaginatedResponse } from '@/types'

// 获取库存列表
export const getInventory = (params?: QueryParams): Promise<PaginatedResponse<Inventory>> => {
  return apiClient.get('/inventory', { params })
}

// 获取库存详情
export const getInventoryItem = (id: number): Promise<Inventory> => {
  return apiClient.get(`/inventory/${id}`)
}

// 更新库存
export const updateInventory = (id: number, data: { quantity: number; min_quantity?: number; max_quantity?: number; location?: string }): Promise<Inventory> => {
  return apiClient.put(`/inventory/${id}`, data)
}

// 获取低库存预警
export const getLowStock = (): Promise<Inventory[]> => {
  return apiClient.get('/inventory/low-stock')
}

// 初始化库存（新产品入库）
export const createInventory = (data: { product_id: number; quantity: number; min_quantity?: number; max_quantity?: number; location?: string }): Promise<Inventory> => {
  return apiClient.post('/inventory', data)
}

// 获取所有产品（用于库存管理下拉选择）
export const getProductsForInventory = async (): Promise<Product[]> => {
  const page = await apiClient.get('/products', { params: { size: 100 } })
  return page.items || page.data || []
}
