import request from '@/utils/request'
import type { PaginationParams, PaginationResult } from '@/types'
import type { Customer } from '@/types'

export interface CustomerCreateParams {
  name: string
  code?: string
  contact_person?: string
  phone?: string
  address?: string
  email?: string
  tax_number?: string
  bank_name?: string
  bank_account?: string
  credit_limit?: number
  payment_terms?: string
  remark?: string
  is_active?: boolean
}

export interface CustomerUpdateParams extends Partial<CustomerCreateParams> {}

export interface CustomerQueryParams extends PaginationParams {
  name?: string
  code?: string
  keyword?: string
  is_active?: boolean
}

// 获取客户列表
export const getCustomerList = (params?: CustomerQueryParams) => {
  return request.get<PaginationResult<Customer>>('/customers', { params })
}

// 获取客户详情
export const getCustomerById = (id: number) => {
  return request.get<Customer>(`/customers/${id}`)
}

export const getCustomers = getCustomerList
export const getCustomer = getCustomerById

// 创建客户
export const createCustomer = (data: CustomerCreateParams) => {
  return request.post<Customer>('/customers', data)
}

// 更新客户
export const updateCustomer = (id: number, data: CustomerUpdateParams) => {
  return request.put<Customer>(`/customers/${id}`, data)
}

// 删除客户
export const deleteCustomer = (id: number) => {
  return request.delete(`/customers/${id}`)
}

export const searchCustomers = (keyword: string) => {
  return request.get<PaginationResult<Customer>>('/customers', {
    params: { keyword, page_size: 50 }
  })
}

// 获取客户对账单
export const getCustomerStatements = (id: number) => {
  return request.get(`/customers/${id}/statements`)
}
