import apiClient from './index'
import type { Product, QueryParams, PaginatedResponse } from '@/types'

const normalizeProduct = (product: Product): Product => ({
  ...product,
  code: product.code || product.product_code,
  unit_price: product.unit_price ?? product.selling_price,
  cost_price: product.cost_price ?? product.purchase_price
})

const normalizeProductPage = (page: PaginatedResponse<Product>): PaginatedResponse<Product> => ({
  ...page,
  items: (page.items || page.data || []).map(normalizeProduct),
  data: (page.data || page.items || []).map(normalizeProduct)
})

export const getProducts = async (params?: QueryParams): Promise<PaginatedResponse<Product>> => {
  const page = await apiClient.get('/products', { params })
  return normalizeProductPage(page)
}

export const getProduct = async (id: number): Promise<Product> => {
  const product = await apiClient.get(`/products/${id}`)
  return normalizeProduct(product)
}

export const createProduct = async (data: Partial<Product>): Promise<Product> => {
  const product = await apiClient.post('/products', data)
  return normalizeProduct(product)
}

export const updateProduct = async (id: number, data: Partial<Product>): Promise<Product> => {
  const product = await apiClient.put(`/products/${id}`, data)
  return normalizeProduct(product)
}

export const deleteProduct = (id: number): Promise<void> => {
  return apiClient.delete(`/products/${id}`)
}

export const searchProducts = async (keyword: string, customerId?: number): Promise<Product[]> => {
  const page = await getProducts({ keyword, customer_id: customerId, size: 50 } as QueryParams)
  return page.items
}
