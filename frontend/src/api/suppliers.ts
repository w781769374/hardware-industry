import apiClient from './index'
import type { Supplier, QueryParams, PaginatedResponse } from '@/types'

// 获取供应商列表
export const getSuppliers = (params?: QueryParams): Promise<PaginatedResponse<Supplier>> => {
  return apiClient.get('/suppliers', { params })
}

// 获取供应商详情
export const getSupplier = (id: number): Promise<Supplier> => {
  return apiClient.get(`/suppliers/${id}`)
}

// 创建供应商
export const createSupplier = (data: Partial<Supplier>): Promise<Supplier> => {
  return apiClient.post('/suppliers', data)
}

// 更新供应商
export const updateSupplier = (id: number, data: Partial<Supplier>): Promise<Supplier> => {
  return apiClient.put(`/suppliers/${id}`, data)
}

// 删除供应商
export const deleteSupplier = (id: number): Promise<void> => {
  return apiClient.delete(`/suppliers/${id}`)
}

// 搜索供应商
export const searchSuppliers = (keyword: string): Promise<Supplier[]> => {
  return apiClient.get('/suppliers', { params: { keyword, size: 50 } })
}
