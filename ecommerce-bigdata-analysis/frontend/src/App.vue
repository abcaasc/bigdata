<template>
  <!-- 登录页：完整页面，无侧边栏 -->
  <div v-if="isLoginPage" class="login-shell">
    <router-view />
  </div>

  <!-- 主布局：侧边栏 + 内容 -->
  <div v-else class="nebula-shell">
    <aside class="sidebar" :class="{ collapsed: collapsed }">
      <!-- Logo -->
      <div class="sidebar-head">
        <div class="brand">
          <div class="brand-mark">
            <svg width="22" height="22" viewBox="0 0 24 24" fill="none">
              <path d="M12 2L2 7L12 12L22 7L12 2Z" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"/>
              <path d="M2 17L12 22L22 17" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"/>
              <path d="M2 12L12 17L22 12" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"/>
            </svg>
          </div>
          <span class="brand-name" v-show="!collapsed">数据星云</span>
        </div>
      </div>

      <!-- 导航 -->
      <nav class="sidebar-nav">
        <template v-for="item in navItems" :key="item.path || item.title">
          <div class="nav-divider" v-if="item.divider"></div>
          <router-link
            v-else
            :to="item.path"
            class="nav-item"
            :class="{ active: isActive(item.path) }"
          >
            <span class="nav-icon-wrap">
              <el-icon :size="20"><component :is="item.icon" /></el-icon>
            </span>
            <span class="nav-text" v-show="!collapsed">{{ item.title }}</span>
            <span class="nav-glow" v-if="isActive(item.path)"></span>
          </router-link>
        </template>
      </nav>

      <!-- 底部：用户信息 + 退出 -->
      <div class="sidebar-foot" v-show="!collapsed">
        <div class="user-info" v-if="userStore.isLoggedIn">
          <div class="user-avatar">{{ userStore.username.charAt(0).toUpperCase() }}</div>
          <div class="user-detail">
            <div class="user-name">{{ userStore.username || '用户' }}</div>
            <el-button text size="small" class="logout-btn" @click="handleLogout">退出登录</el-button>
          </div>
        </div>
        <div class="sys-info">
          <div class="sys-time">{{ timeStr }}</div>
          <div class="sys-version">Nebula v2.0</div>
        </div>
      </div>

      <!-- 折叠触发器 -->
      <button class="sidebar-trigger" @click="collapsed = !collapsed">
        <el-icon><DArrowLeft v-if="!collapsed" /><DArrowRight v-else /></el-icon>
      </button>

      <div class="sidebar-glow"></div>
    </aside>

    <!-- 主内容域 -->
    <main class="main-area">
      <router-view v-slot="{ Component }">
        <transition name="fade" mode="out-in">
          <component :is="Component" />
        </transition>
      </router-view>
    </main>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessageBox, ElMessage } from 'element-plus'
import { useUserStore } from '@/store'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()

const collapsed = ref(false)
const timeStr = ref('')
let timer = null

const isLoginPage = computed(() => route.name === 'Login')

const navItems = [
  { path: '/', icon: 'Monitor', title: '数据驾驶舱' },
  { divider: true },
  { path: '/datasets', icon: 'FolderOpened', title: '数据集列表' },
  { path: '/upload', icon: 'Upload', title: '数据上传' },
  { path: '/analysis', icon: 'DataAnalysis', title: '领域分析' },
  { divider: true },
  { path: '/recommend', icon: 'Connection', title: '智能推荐' },
  { divider: true },
  { path: '/users', icon: 'UserFilled', title: '用户管理' },
]

function isActive(path) {
  if (path === '/') return route.path === '/'
  return route.path.startsWith(path)
}

function tick() {
  const d = new Date()
  timeStr.value = d.toLocaleString('zh-CN', { month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hour12: false })
}

async function handleLogout() {
  try {
    await ElMessageBox.confirm('确定要退出登录吗？', '提示', { confirmButtonText: '确定', cancelButtonText: '取消', type: 'warning' })
    userStore.clearUserInfo()
    ElMessage.success('已退出')
    router.push('/login')
  } catch { /* 取消操作 */ }
}

onMounted(() => { tick(); timer = setInterval(tick, 10000) })
onUnmounted(() => clearInterval(timer))
</script>

<style scoped>
.login-shell {
  width: 100vw;
  height: 100vh;
}

.nebula-shell {
  width: 100vw;
  height: 100vh;
  display: flex;
  background: var(--bg-deep);
}

/* ====== 侧边栏 ====== */
.sidebar {
  width: var(--sidebar-width);
  background: var(--bg-secondary);
  border-right: 1px solid var(--border-default);
  display: flex;
  flex-direction: column;
  flex-shrink: 0;
  position: relative;
  transition: width 0.35s var(--ease-out);
  z-index: 20;
  overflow: hidden;
}
.sidebar.collapsed { width: var(--sidebar-collapsed); }
.sidebar-glow {
  position: absolute;
  top: -120px;
  left: -80px;
  width: 300px;
  height: 300px;
  background: radial-gradient(circle, rgba(6, 182, 212, 0.03) 0%, transparent 70%);
  pointer-events: none;
}
.sidebar-head {
  height: 68px;
  display: flex;
  align-items: center;
  padding: 0 18px;
  border-bottom: 1px solid var(--border-subtle);
  flex-shrink: 0;
}
.brand { display: flex; align-items: center; gap: 12px; }
.brand-mark {
  width: 38px; height: 38px; border-radius: 12px;
  background: var(--gradient-brand);
  display: flex; align-items: center; justify-content: center;
  color: white; flex-shrink: 0;
  box-shadow: 0 4px 12px rgba(6, 182, 212, 0.25);
}
.brand-name {
  font-size: var(--font-size-lg); font-weight: 700;
  background: var(--gradient-brand); -webkit-background-clip: text;
  -webkit-text-fill-color: transparent; background-clip: text;
  white-space: nowrap;
}
.sidebar-nav {
  flex: 1; padding: 14px 10px;
  display: flex; flex-direction: column; gap: 3px; overflow-y: auto;
}
.nav-item {
  display: flex; align-items: center; gap: 14px;
  padding: 11px 14px; border-radius: 11px;
  color: var(--text-tertiary); text-decoration: none;
  font-size: var(--font-size-base); font-weight: 500;
  transition: all var(--duration-fast) var(--ease-out);
  position: relative; white-space: nowrap;
}
.nav-item:hover { background: var(--bg-hover); color: var(--text-secondary); }
.nav-item.active { background: var(--bg-selected); color: var(--cyan-400); }
.nav-icon-wrap { display: flex; align-items: center; justify-content: center; flex-shrink: 0; }
.nav-text { flex: 1; }
.nav-glow {
  position: absolute; right: -10px; top: 50%;
  transform: translateY(-50%);
  width: 3px; height: 22px;
  background: var(--cyan-500);
  border-radius: 3px 0 0 3px;
  box-shadow: 0 0 8px rgba(6, 182, 212, 0.4);
}
.nav-divider { height: 1px; background: var(--border-subtle); margin: 6px 14px; flex-shrink: 0; }

/* 底部 */
.sidebar-foot {
  padding: 14px 18px;
  border-top: 1px solid var(--border-subtle);
  flex-shrink: 0;
}
.user-info {
  display: flex; align-items: center; gap: 10px;
  margin-bottom: 12px;
}
.user-avatar {
  width: 34px; height: 34px; border-radius: 50%;
  background: linear-gradient(135deg, #06b6d4, #8b5cf6);
  color: #fff; display: flex; align-items: center; justify-content: center;
  font-weight: 700; font-size: 14px; flex-shrink: 0;
}
.user-detail { flex: 1; min-width: 0; }
.user-name { font-size: 13px; color: var(--text-secondary); font-weight: 500; }
.logout-btn { font-size: 11px; padding: 0; color: var(--text-muted); }
.logout-btn:hover { color: #f43f5e; }

.sys-info { text-align: center; }
.sys-time { font-family: var(--font-mono); font-size: var(--font-size-xs); color: var(--text-muted); letter-spacing: 1px; }
.sys-version { font-size: var(--font-size-xs); color: var(--text-muted); margin-top: 3px; opacity: 0.5; }

/* 折叠触发器 */
.sidebar-trigger {
  position: absolute; right: -13px; top: 50%;
  transform: translateY(-50%);
  width: 26px; height: 26px; border-radius: 50%;
  border: 1px solid var(--border-default);
  background: var(--bg-elevated); color: var(--text-tertiary);
  cursor: pointer; display: flex; align-items: center; justify-content: center;
  transition: all var(--duration-fast) var(--ease-out); z-index: 25;
}
.sidebar-trigger:hover {
  background: var(--cyan-500); color: white;
  border-color: var(--cyan-500); box-shadow: 0 0 12px rgba(6, 182, 212, 0.3);
}

/* 主内容 */
.main-area {
  flex: 1; overflow: auto;
  background:
    radial-gradient(ellipse at 15% 30%, rgba(6, 182, 212, 0.04) 0%, transparent 50%),
    radial-gradient(ellipse at 85% 70%, rgba(139, 92, 246, 0.04) 0%, transparent 50%);
}

/* 路由切换动画 */
.fade-enter-active, .fade-leave-active { transition: opacity 0.2s ease; }
.fade-enter-from, .fade-leave-to { opacity: 0; }
</style>
