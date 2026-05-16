import apiClient from './index'
import type { DeliveryOrder, Customer, Product, QueryParams, PaginatedResponse } from '@/types'
import { getProducts } from './products'

export const getDeliveryOrders = (params?: QueryParams): Promise<PaginatedResponse<DeliveryOrder>> => {
  return apiClient.get('/delivery-orders', { params })
}

export const getDeliveryOrder = (id: number): Promise<DeliveryOrder> => {
  return apiClient.get(`/delivery-orders/${id}`)
}

export const createDeliveryOrder = (data: {
  customer_id: number
  order_date: string
  delivery_date?: string
  total_amount?: string | number
  remark?: string
  items: { product_id: number; quantity: number; unit_price: string; remark?: string }[]
}): Promise<DeliveryOrder> => {
  return apiClient.post('/delivery-orders', data)
}

export const updateDeliveryOrder = (id: number, data: Partial<Omit<DeliveryOrder, 'total_amount' | 'items'>> & {
  total_amount?: string | number
  items?: { product_id: number; quantity: number; unit_price: string; remark?: string }[]
}): Promise<DeliveryOrder> => {
  return apiClient.put(`/delivery-orders/${id}`, data)
}

export const deleteDeliveryOrder = (id: number): Promise<void> => {
  return apiClient.delete(`/delivery-orders/${id}`)
}

export const sendDeliveryOrder = (id: number): Promise<DeliveryOrder> => {
  return apiClient.post(`/delivery-orders/${id}/submit`)
}

export const submitDeliveryOrder = sendDeliveryOrder

export const confirmDeliveryOrder = (id: number): Promise<DeliveryOrder> => {
  return apiClient.post(`/delivery-orders/${id}/confirm`)
}

export const cancelDeliveryOrder = (id: number): Promise<DeliveryOrder> => {
  return apiClient.post(`/delivery-orders/${id}/cancel`)
}

export const exportDeliveryOrderExcel = (id: number): Promise<Blob> => {
  return apiClient.post(`/delivery-orders/${id}/export-excel`, {}, {
    responseType: 'blob'
  })
}

export const getCustomersForDelivery = async (): Promise<Customer[]> => {
  const page = await apiClient.get('/customers', { params: { size: 100 } })
  return page.items || page.data || []
}

export const getProductsForDelivery = async (customerId?: number): Promise<Product[]> => {
  const page = await getProducts({
    size: 100,
    customer_id: customerId,
    is_active: true
  } as QueryParams)
  return page.items
}
