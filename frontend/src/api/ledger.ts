import apiClient from './index'
import type { Ledger, Customer, QueryParams, PaginatedResponse } from '@/types'

// 获取分类账列表
export const getLedgers = (params?: QueryParams): Promise<PaginatedResponse<Ledger>> => {
  return apiClient.get('/ledger', { params })
}

// 获取客户分类账
export const getCustomerLedger = (customerId: number, params?: QueryParams): Promise<PaginatedResponse<Ledger>> => {
  return apiClient.get(`/ledger/customer/${customerId}`, { params })
}

// 获取分类账详情
export const getLedgerItem = (id: number): Promise<Ledger> => {
  return apiClient.get(`/ledger/${id}`)
}

// 创建分类账记录
export const createLedger = (data: {
  customer_id: number
  transaction_date: string
  transaction_type: 'delivery' | 'payment' | 'adjustment'
  reference_no?: string
  debit_amount?: string
  credit_amount?: string
  remarks?: string
}): Promise<Ledger> => {
  return apiClient.post('/ledger', data)
}

// 更新分类账记录
export const updateLedger = (id: number, data: Partial<Ledger>): Promise<Ledger> => {
  return apiClient.put(`/ledger/${id}`, data)
}

// 删除分类账记录
export const deleteLedger = (id: number): Promise<void> => {
  return apiClient.delete(`/ledger/${id}`)
}

// 获取客户列表（用于下拉选择）
export const getCustomersForLedger = async (): Promise<Customer[]> => {
  const page = await apiClient.get('/customers', { params: { size: 100 } })
  return page.items || page.data || []
}

// 获取客户当前余额
export const getCustomerBalance = (customerId: number): Promise<{ balance: string }> => {
  return apiClient.get(`/ledger/customer/${customerId}/balance`)
}
