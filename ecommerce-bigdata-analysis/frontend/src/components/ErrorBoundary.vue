<template>
  <div class="error-boundary-wrap">
    <slot v-if="!hasError" />
    <div v-else class="eb-fallback">
      <el-icon :size="28" color="#f43f5e"><WarningFilled /></el-icon>
      <p class="eb-msg">{{ errorMessage }}</p>
      <el-button size="small" @click="handleRetry">重试</el-button>
    </div>
  </div>
</template>

<script setup>
import { ref, onErrorCaptured } from 'vue'
import { WarningFilled } from '@element-plus/icons-vue'

const emit = defineEmits(['retry'])
const hasError = ref(false)
const errorMessage = ref('')

onErrorCaptured((err) => {
  hasError.value = true
  errorMessage.value = err.message || '组件渲染异常'
  return false
})

function handleRetry() {
  hasError.value = false
  errorMessage.value = ''
  emit('retry')
}
</script>

<style scoped>
.error-boundary-wrap { width: 100%; height: 100%; }
.eb-fallback {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 12px;
  padding: 40px 20px;
  min-height: 180px;
  background: rgba(244, 63, 94, 0.04);
  border-radius: 12px;
  border: 1px solid rgba(244, 63, 94, 0.12);
}
.eb-msg { color: var(--text-secondary, #6b7280); font-size: 14px; margin: 0; }
</style>
