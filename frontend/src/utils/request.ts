import axios, { AxiosInstance, AxiosError, AxiosResponse } from 'axios'
import { ElMessage, ElLoading } from 'element-plus'
import { normalizeApiResponse, normalizeQueryParams } from '@/api/compat.js'

// 创建 axios 实例
const request: AxiosInstance = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '/api',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json'
  }
})

// 请求队列（用于取消重复请求）
const pendingMap = new Map<string, AbortController>()

// 生成请求 key
const getRequestKey = (config: any): string => {
  return `${config.method}_${config.url}_${JSON.stringify(config.params)}_${JSON.stringify(config.data)}`
}

// 添加请求到 pendingMap
const addPending = (config: any): void => {
  const requestKey = getRequestKey(config)
  const controller = new AbortController()
  config.signal = controller.signal
  pendingMap.set(requestKey, controller)
}

// 移除请求从 pendingMap
const removePending = (config: any): void => {
  const requestKey = getRequestKey(config)
  if (pendingMap.has(requestKey)) {
    const controller = pendingMap.get(requestKey)
    controller?.abort()
    pendingMap.delete(requestKey)
  }
}

// 请求拦截器
request.interceptors.request.use(
  (config) => {
    // 移除重复请求
    removePending(config)
    // 添加新请求到 pendingMap
    addPending(config)

    // 添加 token
    const token = localStorage.getItem('token')
    if (token && config.headers) {
      config.headers.Authorization = `Bearer ${token}`
    }

    config.params = normalizeQueryParams(config.params)

    return config
  },
  (error) => {
    return Promise.reject(error)
  }
)

// 响应拦截器
request.interceptors.response.use(
  (response: AxiosResponse) => {
    // 移除已完成的请求
    removePending(response.config)

    // 直接返回响应数据
    return normalizeApiResponse(response.data)
  },
  (error: AxiosError) => {
    // 移除已完成的请求
    if (error.config) {
      removePending(error.config)
    }

    // 处理不同错误状态
    const status = error.response?.status
    const message = (error.response?.data as any)?.detail || error.message

    switch (status) {
      case 400:
        ElMessage.error(message || '请求参数错误')
        break
      case 401:
        ElMessage.error('登录已过期，请重新登录')
        localStorage.removeItem('token')
        window.location.href = '/login'
        break
      case 403:
        ElMessage.error('没有权限执行此操作')
        break
      case 404:
        ElMessage.error(message || '请求的资源不存在')
        break
      case 500:
        ElMessage.error('服务器内部错误')
        break
      default:
        ElMessage.error(message || '网络请求失败')
    }

    return Promise.reject(error)
  }
)

export default request
