import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { ElMessage } from 'element-plus'
import { login as loginApi, getUserInfo } from '@/api/auth'

export const useAuthStore = defineStore('auth', () => {
  // State
  const token = ref<string>(localStorage.getItem('token') || '')
  const user = ref<any>(null)
  const loading = ref(false)

  // Getters
  const isLoggedIn = computed(() => !!token.value)
  const username = computed(() => user.value?.username || '')

  // Actions
  const setToken = (newToken: string) => {
    token.value = newToken
    localStorage.setItem('token', newToken)
  }

  const clearAuth = () => {
    token.value = ''
    user.value = null
    localStorage.removeItem('token')
  }

  const login = async (credentials: { username: string; password: string }) => {
    loading.value = true
    try {
      // 模拟登录 - 实际项目中调用API
      // const res = await loginApi(credentials)

      // 模拟成功响应
      await new Promise(resolve => setTimeout(resolve, 500))
      const mockToken = 'mock_token_' + Date.now()
      setToken(mockToken)
      user.value = {
        id: 1,
        username: credentials.username,
        email: 'admin@example.com'
      }
      ElMessage.success('登录成功')
      return true
    } catch (error: any) {
      ElMessage.error(error.response?.data?.detail || '登录失败')
      return false
    } finally {
      loading.value = false
    }
  }

  const logout = () => {
    clearAuth()
    ElMessage.success('已退出登录')
    window.location.href = '/login'
  }

  const fetchUserInfo = async () => {
    if (!token.value) return
    try {
      // const res = await getUserInfo()
      // user.value = res.data
    } catch (error) {
      clearAuth()
    }
  }

  return {
    token,
    user,
    loading,
    isLoggedIn,
    username,
    login,
    logout,
    fetchUserInfo,
    setToken,
    clearAuth
  }
})
