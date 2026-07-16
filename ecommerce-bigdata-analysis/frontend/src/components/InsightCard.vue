<template>
  <div class="insight-card" :class="severity">
    <div class="card-indicator"></div>
    <div class="card-content">
      <div class="card-header">
        <el-tag :type="tagType" size="small" effect="plain">{{ severityLabel }}</el-tag>
        <span class="card-title">{{ title }}</span>
      </div>
      <p class="card-desc">{{ description }}</p>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  title: { type: String, default: '' },
  description: { type: String, default: '' },
  severity: { type: String, default: 'info' },
})

const severityMap = {
  critical: { label: '严重', type: 'danger' },
  error: { label: '错误', type: 'danger' },
  warning: { label: '警告', type: 'warning' },
  success: { label: '成功', type: 'success' },
  info: { label: '信息', type: 'info' },
}

const severityLabel = computed(() => severityMap[props.severity]?.label || '信息')
const tagType = computed(() => severityMap[props.severity]?.type || 'info')
</script>

<style scoped>
.insight-card {
  display: flex;
  border-radius: 8px;
  overflow: hidden;
  background: var(--bg-card, #fff);
  border: 1px solid var(--border-color, #e5e7eb);
  transition: box-shadow 0.2s;
}
.insight-card:hover { box-shadow: 0 2px 12px rgba(0,0,0,0.06); }
.card-indicator { width: 4px; flex-shrink: 0; }
.critical .card-indicator { background: #f43f5e; }
.error .card-indicator { background: #ef4444; }
.warning .card-indicator { background: #f59e0b; }
.success .card-indicator { background: #10b981; }
.info .card-indicator { background: #06b6d4; }
.card-content { padding: 12px 16px; flex: 1; }
.card-header { display: flex; align-items: center; gap: 8px; margin-bottom: 6px; }
.card-title { font-weight: 500; font-size: 14px; color: var(--text-primary, #1f2937); }
.card-desc { margin: 0; font-size: 13px; color: var(--text-secondary, #6b7280); line-height: 1.5; }
</style>
