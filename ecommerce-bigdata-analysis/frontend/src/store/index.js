import { defineStore } from 'pinia'
import { createPinia } from 'pinia'
import { ref, computed } from 'vue'
import { getDashboardData } from '@/api'

// 创建 Pinia 实例并导出
export const pinia = createPinia()
export default pinia

/**
 * 用户状态 Store（JWT 版本）
 * 管理用户登录信息、access_token、refresh_token 等
 */
export const useUserStore = defineStore('user', () => {
  // 从 localStorage 恢复状态
  const token = ref(localStorage.getItem('access_token') || '')
  const refreshToken = ref(localStorage.getItem('refresh_token') || '')
  const userInfo = ref(JSON.parse(localStorage.getItem('userInfo') || '{}'))

  // 计算属性
  const isLoggedIn = computed(() => !!token.value)
  const username = computed(() => userInfo.value?.username || '')

  /**
   * 设置 JWT Token
   */
  function setTokens(access, refresh) {
    token.value = access
    refreshToken.value = refresh
    localStorage.setItem('access_token', access)
    localStorage.setItem('refresh_token', refresh)
  }

  /**
   * 设置用户信息
   */
  function setUserInfo(info) {
    userInfo.value = info
    localStorage.setItem('userInfo', JSON.stringify(info))
  }

  /**
   * 清除所有登录信息（登出）
   */
  function clearUserInfo() {
    token.value = ''
    refreshToken.value = ''
    userInfo.value = {}
    localStorage.removeItem('access_token')
    localStorage.removeItem('refresh_token')
    localStorage.removeItem('userInfo')
  }

  return { token, refreshToken, userInfo, isLoggedIn, username, setTokens, setUserInfo, clearUserInfo }
})

/**
 * 大屏数据 Store
 */
export const useDashboardStore = defineStore('dashboard', () => {
  const dashboardData = ref(null)
  const loading = ref(false)
  const currentDatasetId = ref(null)

  async function fetchDashboardData(datasetId) {
    loading.value = true
    if (datasetId) currentDatasetId.value = datasetId
    try {
      const res = await getDashboardData(datasetId || currentDatasetId.value)
      dashboardData.value = res.data
      return res.data
    } finally {
      loading.value = false
    }
  }

  function clearData() {
    dashboardData.value = null
    currentDatasetId.value = null
  }

  return { dashboardData, loading, currentDatasetId, fetchDashboardData, clearData }
})
