import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import type { User, LoginRequest, LoginResponse } from '@/types'
import apiClient from '@/api'

export const useUserStore = defineStore('user', () => {
  // State
  const token = ref<string>(localStorage.getItem('token') || '')
  const user = ref<User | null>(null)
  const loading = ref(false)

  // Getters
  const isLoggedIn = computed(() => !!token.value)
  const isAdmin = computed(() => user.value?.is_superuser || false)

  // Actions
  const setToken = (newToken: string) => {
    token.value = newToken
    localStorage.setItem('token', newToken)
  }

  const clearToken = () => {
    token.value = ''
    user.value = null
    localStorage.removeItem('token')
  }

  const login = async (credentials: LoginRequest): Promise<void> => {
    loading.value = true
    try {
      // 注意：这里假设后端有登录接口，目前使用 mock
      // 实际项目中应该调用真实的登录 API
      // const response = await apiClient.post<LoginResponse>('/auth/login', credentials)

      // 临时 mock 登录
      await new Promise(resolve => setTimeout(resolve, 500))

      const mockUser: User = {
        id: 1,
        username: credentials.username,
        email: 'admin@example.com',
        full_name: '管理员',
        is_active: true,
        is_superuser: true,
        created_at: new Date().toISOString(),
      }

      const mockToken = 'mock_token_' + Date.now()

      setToken(mockToken)
      user.value = mockUser
    } finally {
      loading.value = false
    }
  }

  const logout = async (): Promise<void> => {
    // 如果有后端登出接口，可以在这里调用
    // await apiClient.post('/auth/logout')
    clearToken()
  }

  const fetchUserInfo = async (): Promise<void> => {
    if (!token.value) return

    try {
      // 实际项目中应该调用获取用户信息的 API
      // const response = await apiClient.get<User>('/auth/me')
      // user.value = response

      // 临时 mock
      user.value = {
        id: 1,
        username: 'admin',
        email: 'admin@example.com',
        full_name: '管理员',
        is_active: true,
        is_superuser: true,
        created_at: new Date().toISOString(),
      }
    } catch (error) {
      clearToken()
      throw error
    }
  }

  return {
    // State
    token,
    user,
    loading,
    // Getters
    isLoggedIn,
    isAdmin,
    // Actions
    login,
    logout,
    fetchUserInfo,
    setToken,
    clearToken,
  }
})
