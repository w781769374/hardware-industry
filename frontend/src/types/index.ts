// 通用类型定义

export interface PaginationParams {
  page?: number
  page_size?: number
  size?: number
}

export interface PaginationResult<T> {
  data: T[]
  items?: T[]
  total: number
  page: number
  page_size: number
  pages: number
}

export interface QueryParams extends PaginationParams {
  size?: number
  keyword?: string
  status?: string
  customer_id?: number
  [key: string]: any
}

export interface PaginatedResponse<T> extends PaginationResult<T> {
  items: T[]
}

// 客户类型
export interface Customer {
  id: number
  name: string
  code?: string
  contact?: string
  contact_person?: string
  phone?: string
  address?: string
  email?: string
  tax_id?: string
  tax_number?: string
  bank_info?: string
  bank_name?: string
  bank_account?: string
  credit_limit?: number
  payment_terms?: string
  remark?: string
  remarks?: string
  is_active: boolean
  created_at: string
  updated_at: string
}

export interface Supplier {
  id: number
  name: string
  code?: string
  contact?: string
  contact_person?: string
  phone?: string
  address?: string
  email?: string
  tax_id?: string
  tax_number?: string
  bank_info?: string
  bank_name?: string
  bank_account?: string
  remark?: string
  remarks?: string
  is_active: boolean
  created_at: string
  updated_at: string
}

// 产品类型
export interface Product {
  id: number
  name: string
  product_code?: string
  code?: string
  customer_id?: number
  category?: string
  specification?: string
  unit: string
  purchase_price?: number
  selling_price?: number
  unit_price?: number
  cost_price?: number
  remarks?: string
  default_supplier_id?: number
  is_active: boolean
  created_at: string
  updated_at: string
}

export interface Inventory {
  id: number
  product_id: number
  product?: Product
  quantity: number
  min_quantity: number
  max_quantity?: number | null
  location?: string
  remark?: string
  created_at: string
  updated_at: string
}

// 送货单明细
export interface DeliveryOrderItem {
  id: number
  delivery_order_id: number
  product_id: number
  product?: Product
  quantity: number
  unit_price: number
  amount: number
  remark?: string
  created_at: string
  updated_at: string
}

// 送货单
export interface DeliveryOrder {
  id: number
  order_no: string
  customer_id: number
  customer?: Customer
  order_date: string
  delivery_date?: string
  status: 'draft' | 'pending' | 'processing' | 'delivered' | 'confirmed' | 'reconciled' | 'cancelled'
  total_amount: number
  items?: DeliveryOrderItem[]
  remark?: string
  created_by?: string
  created_at: string
  updated_at: string
}

// 对账单明细
export interface StatementItem {
  id: number
  statement_id: number
  delivery_order_id: number
  delivery_order?: DeliveryOrder
  amount: number
  created_at: string
  updated_at: string
}

// 对账单
export interface Statement {
  id: number
  statement_no: string
  customer_id: number
  customer?: Customer
  period_start: string
  period_end: string
  year: number
  month: number
  opening_balance: number
  current_amount: number
  total_receivable: number
  received_amount: number
  closing_balance: number
  total_amount: number
  delivery_count: number
  status: 'draft' | 'confirmed' | 'sent' | 'settled'
  remark?: string
  created_by?: string
  confirmed_by?: string
  confirmed_at?: string
  created_at: string
  updated_at: string
  items?: StatementItem[]
}

export interface Ledger {
  id: number
  customer_id: number
  customer?: Customer
  customer_name?: string
  contact_person?: string
  phone?: string
  transaction_date?: string
  transaction_type?: 'delivery' | 'payment' | 'adjustment'
  reference_no?: string
  debit_amount?: number
  credit_amount?: number
  balance?: number
  total_receivable?: number
  total_received?: number
  total_outstanding?: number
  remark?: string
  remarks?: string
  created_at?: string
  updated_at?: string
}

// 用户
export interface User {
  id: number
  username: string
  email: string
  full_name?: string
  is_active: boolean
  is_superuser?: boolean
  created_at: string
}

export interface LoginRequest {
  username: string
  password: string
}

// 登录响应
export interface LoginResult {
  access_token: string
  token_type: string
  user: User
}

export type LoginResponse = LoginResult
