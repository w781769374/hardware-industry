import apiClient from './index'
import type { DeliveryOrder, DeliveryOrderItem, Customer, Product, QueryParams, PaginatedResponse } from '@/types'

// 获取送货单列表
export const getDeliveryOrders = (params?: QueryParams): Promise<PaginatedResponse<DeliveryOrder>> => {
  return apiClient.get('/delivery-orders', { params })
}

// 获取送货单详情
export const getDeliveryOrder = (id: number): Promise<DeliveryOrder> => {
  return apiClient.get(`/delivery-orders/${id}`)
}

// 创建送货单
export const createDeliveryOrder = (data: {
  customer_id: number
  order_date: string
  delivery_date?: string
  total_amount?: string
  remarks?: string
  items: { product_id: number; quantity: number; unit_price: string; remarks?: string }[]
}): Promise<DeliveryOrder> => {
  return apiClient.post('/delivery-orders', data)
}

// 更新送货单
export const updateDeliveryOrder = (id: number, data: Partial<DeliveryOrder>): Promise<DeliveryOrder> => {
  return apiClient.put(`/delivery-orders/${id}`, data)
}

// 删除送货单
export const deleteDeliveryOrder = (id: number): Promise<void> => {
  return apiClient.delete(`/delivery-orders/${id}`)
}

// 提交送货单
export const submitDeliveryOrder = (id: number): Promise<DeliveryOrder> => {
  return apiClient.post(`/delivery-orders/${id}/submit`)
}

// 确认送货单
export const confirmDeliveryOrder = (id: number): Promise<DeliveryOrder> => {
  return apiClient.post(`/delivery-orders/${id}/confirm`)
}

// 取消送货单
export const cancelDeliveryOrder = (id: number): Promise<DeliveryOrder> => {
  return apiClient.post(`/delivery-orders/${id}/cancel`)
}

// 获取客户列表（用于下拉选择）
export const getCustomersForDelivery = (): Promise<Customer[]> => {
  return apiClient.get('/customers', { params: { size: 1000 } })
}

// 获取产品列表（用于下拉选择）
export const getProductsForDelivery = (): Promise<Product[]> => {
  return apiClient.get('/products', { params: { size: 1000 } })
}
