import request from '@/utils/request'

export interface DashboardStats {
  customer_count: number
  product_count: number
  order_count: number
  statement_count: number
  total_amount: number
  pending_orders: number
  low_stock_count: number
}

export interface RecentOrder {
  id: number
  order_no: string
  customer_name: string
  total_amount: number
  status: string
  created_at: string
}

export interface MonthlyData {
  month: string
  order_count: number
  total_amount: number
}

// 获取仪表盘统计数据
export const getDashboardStats = () => {
  return request.get<DashboardStats>('/dashboard/stats')
}

// 获取最近订单
export const getRecentOrders = (limit: number = 10) => {
  return request.get<RecentOrder[]>('/dashboard/recent-orders', {
    params: { limit }
  })
}

// 获取月度统计数据
export const getMonthlyStats = (year?: number) => {
  return request.get<MonthlyData[]>('/dashboard/monthly-stats', {
    params: { year }
  })
}

// 获取待处理任务
export const getPendingTasks = () => {
  return request.get('/dashboard/pending-tasks')
}
