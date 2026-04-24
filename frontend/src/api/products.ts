import apiClient from './index'
import type { Product, QueryParams, PaginatedResponse } from '@/types'

// 获取产品列表
export const getProducts = (params?: QueryParams): Promise<PaginatedResponse<Product>> => {
  return apiClient.get('/products', { params })
}

// 获取产品详情
export const getProduct = (id: number): Promise<Product> => {
  return apiClient.get(`/products/${id}`)
}

// 创建产品
export const createProduct = (data: Partial<Product>): Promise<Product> => {
  return apiClient.post('/products', data)
}

// 更新产品
export const updateProduct = (id: number, data: Partial<Product>): Promise<Product> => {
  return apiClient.put(`/products/${id}`, data)
}

// 删除产品
export const deleteProduct = (id: number): Promise<void> => {
  return apiClient.delete(`/products/${id}`)
}

// 搜索产品
export const searchProducts = (keyword: string): Promise<Product[]> => {
  return apiClient.get('/products', { params: { keyword, size: 50 } })
}
