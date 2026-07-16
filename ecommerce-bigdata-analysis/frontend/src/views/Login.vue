<template>
  <div class="login-page">
    <!-- 背景装饰 -->
    <div class="bg-grid"></div>
    <div class="bg-orb bg-orb-1"></div>
    <div class="bg-orb bg-orb-2"></div>
    <div class="bg-orb bg-orb-3"></div>

    <div class="login-container">
      <!-- 左侧品牌区 -->
      <div class="brand-section">
        <div class="brand-logo">
          <svg width="48" height="48" viewBox="0 0 24 24" fill="none">
            <path d="M12 2L2 7L12 12L22 7L12 2Z" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"/>
            <path d="M2 17L12 22L22 17" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"/>
            <path d="M2 12L12 17L22 12" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"/>
          </svg>
        </div>
        <h1 class="brand-title">电商大数据系统</h1>
        <p class="brand-desc">智能分析 · 数据驱动 · 洞察未来</p>
        <div class="brand-features">
          <div class="feature-item" v-for="f in features" :key="f">
            <el-icon :size="16"><Check /></el-icon> {{ f }}
          </div>
        </div>
      </div>

      <!-- 右侧登录表单 -->
      <div class="form-section">
        <div class="form-card">
          <h2 class="form-title">{{ isRegister ? '创建账户' : '欢迎回来' }}</h2>
          <p class="form-subtitle">{{ isRegister ? '注册后即可使用全部功能' : '登录以继续使用系统' }}</p>

          <!-- 登录表单 -->
          <el-form v-if="!isRegister" ref="loginFormRef" :model="loginForm" :rules="loginRules" label-position="top" class="login-form" @keyup.enter="handleLogin">
            <el-form-item label="用户名" prop="username">
              <el-input v-model="loginForm.username" placeholder="请输入用户名" :prefix-icon="User" size="large" />
            </el-form-item>
            <el-form-item label="密码" prop="password">
              <el-input v-model="loginForm.password" type="password" placeholder="请输入密码" :prefix-icon="Lock" size="large" show-password />
            </el-form-item>
            <el-form-item>
              <el-button type="primary" size="large" class="submit-btn" @click="handleLogin" :loading="loading">
                {{ loading ? '登录中...' : '登 录' }}
              </el-button>
            </el-form-item>
          </el-form>

          <!-- 注册表单 -->
          <el-form v-else ref="registerFormRef" :model="registerForm" :rules="registerRules" label-position="top" class="login-form" @keyup.enter="handleRegister">
            <el-form-item label="用户名" prop="username">
              <el-input v-model="registerForm.username" placeholder="请输入用户名" :prefix-icon="User" size="large" />
            </el-form-item>
            <el-form-item label="邮箱" prop="email">
              <el-input v-model="registerForm.email" placeholder="请输入邮箱（选填）" :prefix-icon="Message" size="large" />
            </el-form-item>
            <el-form-item label="密码" prop="password">
              <el-input v-model="registerForm.password" type="password" placeholder="至少8位，含大小写字母和数字" :prefix-icon="Lock" size="large" show-password />
            </el-form-item>
            <el-form-item label="确认密码" prop="confirmPassword">
              <el-input v-model="registerForm.confirmPassword" type="password" placeholder="再次输入密码" :prefix-icon="Lock" size="large" show-password />
            </el-form-item>
            <!-- 密码强度提示 -->
            <div v-if="registerForm.password" class="pwd-strength">
              <div class="strength-bar">
                <div class="strength-fill" :style="{ width: strengthPercent + '%', background: strengthColor }"></div>
              </div>
              <span class="strength-label" :style="{ color: strengthColor }">{{ strengthLabel }}</span>
            </div>
            <el-form-item>
              <el-button type="primary" size="large" class="submit-btn" @click="handleRegister" :loading="loading">
                {{ loading ? '注册中...' : '注 册' }}
              </el-button>
            </el-form-item>
          </el-form>

          <!-- 切换模式 -->
          <div class="switch-mode">
            <span>{{ isRegister ? '已有账户？' : '没有账户？' }}</span>
            <el-button text type="primary" @click="toggleMode">
              {{ isRegister ? '立即登录' : '立即注册' }}
            </el-button>
          </div>

          <!-- 错误提示 -->
          <div v-if="errorMsg" class="error-msg">
            <el-icon :size="16"><WarningFilled /></el-icon> {{ errorMsg }}
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { useRouter } from 'vue-router'
import { User, Lock, Message, Check, WarningFilled } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import { useUserStore } from '@/store'

const router = useRouter()
const userStore = useUserStore()

const features = ['数据驾驶舱实时监控', '电商领域智能分析', '多格式报告导出', '个性化数据集管理']

// ====== 登录状态 ======
const isRegister = ref(false)
const loading = ref(false)
const errorMsg = ref('')

// ====== 登录表单 ======
const loginFormRef = ref(null)
const loginForm = ref({ username: '', password: '' })
const loginRules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }],
}

// ====== 注册表单 ======
const registerFormRef = ref(null)
const registerForm = ref({ username: '', email: '', password: '', confirmPassword: '' })
const validateConfirm = (rule, value, callback) => {
  if (value !== registerForm.value.password) callback(new Error('两次输入的密码不一致'))
  else callback()
}
const registerRules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 8, message: '密码长度不能少于8位', trigger: 'blur' },
    { pattern: /[A-Z]/, message: '必须包含大写字母', trigger: 'blur' },
    { pattern: /[a-z]/, message: '必须包含小写字母', trigger: 'blur' },
    { pattern: /\d/, message: '必须包含数字', trigger: 'blur' },
  ],
  confirmPassword: [
    { required: true, message: '请确认密码', trigger: 'blur' },
    { validator: validateConfirm, trigger: 'blur' },
  ],
}

// ====== 密码强度 ======
const strengthPercent = computed(() => {
  const pwd = registerForm.value.password
  if (!pwd) return 0
  let score = 0
  if (pwd.length >= 8) score += 25
  if (/[A-Z]/.test(pwd)) score += 20
  if (/[a-z]/.test(pwd)) score += 20
  if (/\d/.test(pwd)) score += 15
  if (/[^A-Za-z0-9]/.test(pwd)) score += 20
  return Math.min(score, 100)
})
const strengthColor = computed(() => {
  if (strengthPercent.value < 40) return '#f43f5e'
  if (strengthPercent.value < 70) return '#f59e0b'
  return '#10b981'
})
const strengthLabel = computed(() => {
  if (strengthPercent.value < 40) return '弱'
  if (strengthPercent.value < 70) return '中'
  return '强'
})

// ====== 登录 ======
async function handleLogin() {
  const valid = await loginFormRef.value.validate().catch(() => false)
  if (!valid) return
  loading.value = true
  errorMsg.value = ''
  try {
    const res = await fetch('/auth/login/', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(loginForm.value),
    })
    if (!res.ok) {
      const data = await res.json()
      throw new Error(data.detail || data.message || '登录失败')
    }
    const data = await res.json()
    userStore.setTokens(data.access, data.refresh)
    userStore.setUserInfo(data.user || { username: loginForm.value.username })
    ElMessage.success('登录成功')
    router.push('/')
  } catch (e) {
    errorMsg.value = e.message
  } finally {
    loading.value = false
  }
}

// ====== 注册 ======
async function handleRegister() {
  const valid = await registerFormRef.value.validate().catch(() => false)
  if (!valid) return
  loading.value = true
  errorMsg.value = ''
  try {
    const res = await fetch('/api/register/', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        username: registerForm.value.username,
        email: registerForm.value.email,
        password: registerForm.value.password,
      }),
    })
    if (!res.ok) {
      const data = await res.json()
      const msg = data.password?.[0] || data.username?.[0] || data.message || data.detail || '注册失败'
      throw new Error(msg)
    }
    const data = await res.json()
    userStore.setTokens(data.access, data.refresh)
    userStore.setUserInfo(data.user || { username: registerForm.value.username })
    ElMessage.success('注册成功')
    router.push('/')
  } catch (e) {
    errorMsg.value = e.message
  } finally {
    loading.value = false
  }
}

function toggleMode() {
  isRegister.value = !isRegister.value
  errorMsg.value = ''
}
</script>

<style scoped>
.login-page {
  width: 100vw;
  height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #0a0e1a;
  position: relative;
  overflow: hidden;
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
}

/* 背景网格 */
.bg-grid {
  position: absolute;
  inset: 0;
  background-image:
    linear-gradient(rgba(6, 182, 212, 0.03) 1px, transparent 1px),
    linear-gradient(90deg, rgba(6, 182, 212, 0.03) 1px, transparent 1px);
  background-size: 40px 40px;
}

/* 发光球 */
.bg-orb {
  position: absolute;
  border-radius: 50%;
  filter: blur(80px);
  pointer-events: none;
}
.bg-orb-1 { width: 400px; height: 400px; background: rgba(6, 182, 212, 0.08); top: -100px; right: -100px; }
.bg-orb-2 { width: 300px; height: 300px; background: rgba(139, 92, 246, 0.06); bottom: -80px; left: -80px; }
.bg-orb-3 { width: 200px; height: 200px; background: rgba(16, 185, 129, 0.05); bottom: 20%; right: 15%; }

/* 容器 */
.login-container {
  display: flex;
  width: 880px;
  max-width: 94vw;
  min-height: 520px;
  background: rgba(15, 23, 42, 0.85);
  backdrop-filter: blur(20px);
  border-radius: 24px;
  border: 1px solid rgba(255,255,255,0.06);
  box-shadow: 0 25px 60px rgba(0,0,0,0.5);
  overflow: hidden;
  position: relative;
  z-index: 1;
}

/* 左侧品牌区 */
.brand-section {
  flex: 1;
  padding: 48px 40px;
  display: flex;
  flex-direction: column;
  justify-content: center;
  background: linear-gradient(135deg, rgba(6, 182, 212, 0.05), rgba(139, 92, 246, 0.05));
  border-right: 1px solid rgba(255,255,255,0.04);
}

.brand-logo {
  width: 64px;
  height: 64px;
  border-radius: 18px;
  background: linear-gradient(135deg, #06b6d4, #8b5cf6);
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  margin-bottom: 24px;
  box-shadow: 0 8px 24px rgba(6, 182, 212, 0.2);
}

.brand-title {
  font-size: 26px;
  font-weight: 700;
  color: #f1f5f9;
  margin: 0 0 8px;
}

.brand-desc {
  font-size: 14px;
  color: #64748b;
  margin: 0 0 32px;
}

.brand-features {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.feature-item {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 13px;
  color: #94a3b8;
}

/* 右侧表单区 */
.form-section {
  width: 400px;
  padding: 48px 40px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.form-card {
  width: 100%;
}

.form-title {
  font-size: 22px;
  font-weight: 700;
  color: #f1f5f9;
  margin: 0 0 6px;
}

.form-subtitle {
  font-size: 13px;
  color: #64748b;
  margin: 0 0 28px;
}

.login-form {
  margin-bottom: 4px;
}

.login-form :deep(.el-form-item__label) {
  color: #94a3b8;
  font-size: 13px;
  padding-bottom: 4px;
}

.login-form :deep(.el-input__wrapper) {
  background: rgba(30, 41, 59, 0.6);
  border: 1px solid rgba(255,255,255,0.06);
  box-shadow: none;
  border-radius: 10px;
  padding: 4px 12px;
}

.login-form :deep(.el-input__wrapper:hover) {
  border-color: rgba(6, 182, 212, 0.3);
}

.login-form :deep(.el-input__wrapper.is-focus) {
  border-color: #06b6d4;
  box-shadow: 0 0 0 1px rgba(6, 182, 212, 0.2);
}

.login-form :deep(.el-input__inner) {
  color: #e2e8f0;
  font-size: 14px;
}

.login-form :deep(.el-input__prefix) {
  color: #475569;
}

.submit-btn {
  width: 100%;
  height: 44px;
  border-radius: 10px;
  font-size: 15px;
  font-weight: 600;
  background: linear-gradient(135deg, #06b6d4, #0891b2);
  border: none;
  margin-top: 8px;
}

.submit-btn:hover {
  background: linear-gradient(135deg, #0891b2, #0e7490);
  box-shadow: 0 4px 16px rgba(6, 182, 212, 0.3);
}

/* 密码强度 */
.pwd-strength {
  display: flex;
  align-items: center;
  gap: 8px;
  margin: -4px 0 16px;
}
.strength-bar {
  flex: 1;
  height: 4px;
  background: rgba(255,255,255,0.06);
  border-radius: 2px;
  overflow: hidden;
}
.strength-fill {
  height: 100%;
  border-radius: 2px;
  transition: all 0.3s ease;
}
.strength-label {
  font-size: 11px;
  min-width: 20px;
  text-align: right;
}

/* 切换 */
.switch-mode {
  text-align: center;
  font-size: 13px;
  color: #64748b;
  margin-top: 16px;
}

/* 错误 */
.error-msg {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-top: 12px;
  padding: 10px 14px;
  background: rgba(244, 63, 94, 0.08);
  border-radius: 8px;
  color: #fb7185;
  font-size: 13px;
}
</style>
