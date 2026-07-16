import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  // ====== 登录页 ======
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/views/Login.vue'),
    meta: { title: '登录', guest: true },
  },

  // ====== 诊断测试页 ======
  {
    path: '/test',
    name: 'TestPage',
    component: () => import('@/views/TestPage.vue'),
    meta: { title: '系统诊断', guest: true },
  },

  // ====== 动态大屏 ======
  {
    path: '/',
    name: 'DynamicDashboard',
    component: () => import('@/views/dynamic/DynamicDashboard.vue'),
    meta: { title: '数据大屏', icon: 'Monitor', auth: true },
  },

  // ====== 数据上传与数据集管理 ======
  {
    path: '/upload',
    name: 'UploadDataset',
    component: () => import('@/views/dynamic/UploadDataset.vue'),
    meta: { title: '数据上传', icon: 'Upload', auth: true },
  },
  {
    path: '/datasets',
    name: 'DatasetList',
    component: () => import('@/views/dynamic/DatasetList.vue'),
    meta: { title: '数据集列表', icon: 'FolderOpened', auth: true },
  },

  // ====== 动态大屏（按数据集ID路由） ======
  {
    path: '/dashboard/:id',
    name: 'DashboardById',
    component: () => import('@/views/dynamic/DynamicDashboard.vue'),
    meta: { title: '动态大屏', icon: 'Monitor', auth: true },
  },

  // ====== 分析报告 ======
  {
    path: '/analysis/:datasetId?',
    name: 'DomainAnalysis',
    component: () => import('@/views/DomainAnalysis.vue'),
    meta: { title: '领域分析', icon: 'DataAnalysis', auth: true },
  },
  {
    path: '/compare',
    name: 'CompareAnalysis',
    component: () => import('@/views/CompareAnalysis.vue'),
    meta: { title: '对比分析', icon: 'Histogram', auth: true },
  },
  {
    path: '/insights/:reportId',
    name: 'InsightsReport',
    component: () => import('@/views/InsightsReport.vue'),
    meta: { title: '分析报告', icon: 'Reading', auth: true },
  },
  {
    path: '/reports',
    name: 'ReportCenter',
    component: () => import('@/views/ReportCenter.vue'),
    meta: { title: '报告中心', icon: 'Tickets', auth: true },
  },

  // ====== 智能推荐 ======
  {
    path: '/recommend',
    name: 'RecommendationAnalysis',
    component: () => import('@/views/RecommendationAnalysis.vue'),
    meta: { title: '智能推荐', icon: 'Connection', auth: true },
  },

  // ====== 系统管理 ======
  {
    path: '/users',
    name: 'UserManagement',
    component: () => import('@/views/UserManagement.vue'),
    meta: { title: '用户管理', icon: 'UserFilled', auth: true },
  },

  // 旧页面保留（可通过 URL 直接访问，但不在侧边栏展示）
  {
    path: '/dashboard-old',
    name: 'DashboardLegacy',
    component: () => import('@/views/Dashboard.vue'),
    meta: { guest: true },
  },
  {
    path: '/behavior-trend',
    name: 'BehaviorTrend',
    component: () => import('@/views/BehaviorTrend.vue'),
    meta: { guest: true },
  },
  {
    path: '/product-rank',
    name: 'ProductRank',
    component: () => import('@/views/ProductRank.vue'),
    meta: { guest: true },
  },
  {
    path: '/user-portrait',
    name: 'UserPortrait',
    component: () => import('@/views/UserPortrait.vue'),
    meta: { guest: true },
  },
  {
    path: '/funnel',
    name: 'FunnelAnalysis',
    component: () => import('@/views/FunnelAnalysis.vue'),
    meta: { guest: true },
  },
  {
    path: '/region-map',
    name: 'RegionMap',
    component: () => import('@/views/RegionMap.vue'),
    meta: { guest: true },
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

// ====== 导航守卫：未登录跳转登录页 ======
router.beforeEach((to, from, next) => {
  const token = localStorage.getItem('access_token')
  if (to.meta.auth && !token) {
    next({ name: 'Login', query: { redirect: to.fullPath !== '/login' ? to.fullPath : undefined } })
  } else if (to.name === 'Login' && token) {
    next({ name: 'DynamicDashboard' })
  } else {
    next()
  }
})

export default router
