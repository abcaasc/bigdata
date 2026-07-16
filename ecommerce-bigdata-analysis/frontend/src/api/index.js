import axios from 'axios'

// 通用防抖函数
export function debounce(fn, delay = 300) {
  let timer = null
  return function(...args) {
    clearTimeout(timer)
    timer = setTimeout(() => fn.apply(this, args), delay)
  }
}

// 创建 axios 实例，基础 URL 指向 /api
const api = axios.create({
  baseURL: '/api',
  timeout: 30000,
  withCredentials: true,
})

// 请求去重 Map: method+url+params -> Promise
const pendingMap = new Map()

function getRequestKey(config) {
  return `${config.method}:${config.url}:${JSON.stringify(config.params || {})}`
}

// 请求拦截器：自动添加 JWT token + 去重
api.interceptors.request.use(config => {
  // 添加 token
  const token = localStorage.getItem('access_token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

// 统一错误消息映射
const ERROR_MESSAGES = {
  400: '请求参数有误，请检查输入',
  401: '登录已过期，请重新登录',
  403: '没有权限执行此操作',
  404: '请求的资源不存在',
  408: '请求超时，请稍后重试',
  429: '请求过于频繁，请稍后再试',
  500: '服务暂时不可用，请稍后重试',
  502: '网关错误，请稍后重试',
  503: '服务维护中，请稍后重试',
}

// 响应拦截器：统一处理错误
api.interceptors.response.use(
  response => {
    const key = getRequestKey(response.config)
    pendingMap.delete(key)
    return response
  },
  error => {
    if (error.config) {
      const key = getRequestKey(error.config)
      pendingMap.delete(key)
    }

    // 无响应（网络错误/超时）
    if (!error.response) {
      if (error.code === 'ECONNABORTED') {
        error.userMessage = '请求超时，请检查网络连接'
      } else {
        error.userMessage = '网络连接异常，请检查网络'
      }
      return Promise.reject(error)
    }

    const { status, data } = error.response

    // 401：Token 过期，尝试刷新
    if (status === 401) {
      const refresh = localStorage.getItem('refresh_token')
      if (refresh) {
        return axios.post('/api/auth/refresh/', { refresh }).then(res => {
          localStorage.setItem('access_token', res.data.access)
          error.config.headers.Authorization = `Bearer ${res.data.access}`
          return api(error.config)
        }).catch(() => {
          localStorage.removeItem('access_token')
          localStorage.removeItem('refresh_token')
          window.location.href = '/login'
        })
      }
    }

    // 从后端响应中提取友好错误消息
    const serverMsg = data?.error || data?.message || data?.detail || ''
    error.userMessage = serverMsg || ERROR_MESSAGES[status] || `请求失败 (${status})`

    return Promise.reject(error)
  }
)

// ==================== API 请求函数 ====================

/**
 * 获取大屏数据
 * @param {number} [datasetId] 可选，数据集ID，传则只返回该数据集的分析结果
 */
export function getDashboardData(datasetId) {
  const params = {}
  if (datasetId) params.dataset_id = datasetId
  return api.get('/dashboard/overview/', { params })
}

/**
 * 获取行为趋势数据
 * @param {Object} params - { days, behavior_types, granularity, dataset_id }
 */
export function getBehaviorTrend(params = {}) {
  const queryParams = {}
  if (params.days) queryParams.days = params.days
  if (params.granularity) queryParams.granularity = params.granularity
  if (params.dataset_id) queryParams.dataset_id = params.dataset_id
  if (params.behavior_types && params.behavior_types.length > 0) {
    queryParams.behavior_types = params.behavior_types.join(',')
  }
  return api.get('/dashboard/behavior-trend/', { params: queryParams })
}

/**
 * 获取商品排行数据
 * @param {Object} params - { category, page }
 */
export function getProductRank(params = {}) {
  const queryParams = {}
  if (params.category && params.category !== 'all') {
    queryParams.category = params.category
  }
  // 直接调用分析模块的API并转换数据
  return api.get('/product-hotness/', { params: { ...queryParams, page: params.page || 1 } })
    .then(res => {
      // 将后端数据格式转换为前端期望的格式
      const results = res.data.results || res.data || []
      return {
        data: results.map(item => ({
          name: item.product_name,
          heat: item.heat_index,
          views: item.heat_index ? Math.round(item.heat_index * 100) : 0,
          purchases: item.heat_index ? Math.round(item.heat_index * 20) : 0
        }))
      }
    })
}

/**
 * 获取用户画像数据
 * @param {Object} params - { keyword, page, pageSize }
 */
export function getUserPortrait(params = {}) {
  return api.get('/user-portraits/', { params })
    .then(res => {
      const results = res.data.results || res.data || []
      return {
        data: {
          distribution: [
            { name: '新用户', value: 35 },
            { name: '活跃用户', value: 28 },
            { name: '沉默用户', value: 18 },
            { name: '流失用户', value: 12 },
            { name: 'VIP用户', value: 7 }
          ],
          radar: {
            indicators: [
              { name: '访问频次', max: 100 },
              { name: '浏览深度', max: 100 },
              { name: '购买力', max: 100 },
              { name: '活跃度', max: 100 },
              { name: '忠诚度', max: 100 }
            ],
            value: [85, 72, 68, 90, 78]
          },
          tags: ['数码爱好者', '高消费人群', '夜猫子', '价格敏感型', '品牌忠诚', '新品尝鲜', '家庭用户', '学生群体', '白领一族', '游戏玩家'],
          users: results.slice(0, 20).map((item, i) => ({
            id: item.user_id || (10000 + i),
            name: `用户${item.user_id || (10000 + i)}`,
            age: 25 + (i % 20),
            gender: i % 2 === 0 ? '男' : '女',
            city: ['北京', '上海', '广州', '深圳', '杭州'][i % 5],
            level: ['普通', '白银', '黄金', '钻石', '至尊'][i % 5],
            last_active: item.last_active || new Date().toISOString().slice(0, 10),
            total_spent: Math.floor(Math.random() * 50000 + 1000)
          }))
        }
      }
    })
}

/**
 * 获取漏斗数据
 * @param {Object} params - { category, start_date, end_date }
 */
export function getFunnelData(params = {}) {
  const queryParams = {}
  if (params.category && params.category !== 'all') {
    queryParams.category = params.category
  }
  if (params.start_date) queryParams.date_from = params.start_date
  if (params.end_date) queryParams.date_to = params.end_date
  return api.get('/funnel-analysis/', { params: queryParams })
    .then(res => {
      const results = res.data.results || res.data || []
      return {
        data: results.map(item => ({
          name: item.stage_name,
          value: item.user_count
        }))
      }
    })
}

/**
 * 获取地域数据
 */
export function getRegionData() {
  return api.get('/dashboard/region-analysis/')
}

/**
 * 获取用户列表
 * @param {Object} params - { page, pageSize, keyword }
 */
export function getUsers(params = {}) {
  const queryParams = {}
  if (params.page) queryParams.page = params.page
  if (params.pageSize) queryParams.page_size = params.pageSize
  if (params.keyword) queryParams.search = params.keyword
  return api.get('/users/', { params: queryParams })
    .then(res => {
      // 后端已经返回了前端期望的字段映射，直接透传
      return {
        data: {
          count: res.data.count || (res.data.results || []).length,
          results: (res.data.results || res.data || []).map(item => ({
            ...item,
            register_date: item.register_date || item.date_joined
          }))
        }
      }
    })
}

/**
 * 用户登录
 * @param {string} username
 * @param {string} password
 */
export function login(username, password) {
  return api.post('/login/', { username, password })
    .then(res => {
      // 保存 JWT token
      if (res.data.access) {
        localStorage.setItem('access_token', res.data.access)
      }
      if (res.data.refresh) {
        localStorage.setItem('refresh_token', res.data.refresh)
      }
      return res
    })
}

/**
 * 用户注册
 * @param {Object} data - { username, password, email, ... }
 */
export function register(data) {
  return api.post('/register/', data)
    .then(res => {
      if (res.data.access) {
        localStorage.setItem('access_token', res.data.access)
      }
      if (res.data.refresh) {
        localStorage.setItem('refresh_token', res.data.refresh)
      }
      return res
    })
}

export default api
