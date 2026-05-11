import apiClient from './index'
import type { Statement, StatementItem, Customer, DeliveryOrder, QueryParams, PaginatedResponse } from '@/types'

// 获取对账单列表
export const getStatements = (params?: QueryParams): Promise<PaginatedResponse<Statement>> => {
  return apiClient.get('/statements', { params })
}

// 获取对账单详情
export const getStatement = (id: number): Promise<Statement> => {
  return apiClient.get(`/statements/${id}`)
}

// 创建对账单
export const createStatement = (data: {
  customer_id: number
  period_start: string
  period_end: string
  remark?: string
  delivery_order_ids: number[]
}): Promise<Statement> => {
  return apiClient.post('/statements', data)
}

// 更新对账单
export const updateStatement = (id: number, data: Partial<Statement>): Promise<Statement> => {
  return apiClient.put(`/statements/${id}`, data)
}

// 删除对账单
export const deleteStatement = (id: number): Promise<void> => {
  return apiClient.delete(`/statements/${id}`)
}

// 确认对账单
export const confirmStatement = (id: number): Promise<Statement> => {
  return apiClient.post(`/statements/${id}/confirm`)
}

// 发送对账单
export const sendStatement = (id: number): Promise<Statement> => {
  return apiClient.post(`/statements/${id}/send`)
}

// 结算对账单
export const settleStatement = (id: number): Promise<Statement> => {
  return apiClient.post(`/statements/${id}/settle`)
}

// 获取客户列表（用于下拉选择）
export const getCustomersForStatement = async (): Promise<Customer[]> => {
  const page = await apiClient.get('/customers', { params: { size: 100 } })
  return page.items || page.data || []
}

// 获取客户的待对账送货单
export const getPendingDeliveryOrders = (customerId: number, startDate?: string, endDate?: string): Promise<DeliveryOrder[]> => {
  return apiClient.get('/delivery-orders', {
    params: {
      customer_id: customerId,
      status: 'confirmed',
      start_date: startDate,
      end_date: endDate,
      size: 100,
    },
  })
}

// 导出对账单Excel
export const exportStatementExcel = (id: number): Promise<Blob> => {
  return apiClient.post(`/statements/${id}/export-excel`, {}, {
    responseType: 'blob'
  })
}
