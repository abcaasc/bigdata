<template>
  <div class="quality-gauge">
    <div class="gauge-ring">
      <svg viewBox="0 0 120 120">
        <circle cx="60" cy="60" r="52" fill="none" stroke="#e5e7eb" stroke-width="8" />
        <circle
          cx="60" cy="60" r="52" fill="none"
          :stroke="color" stroke-width="8"
          stroke-linecap="round"
          :stroke-dasharray="circumference"
          :stroke-dashoffset="offset"
          transform="rotate(-90, 60, 60)"
          style="transition: stroke-dashoffset 1s ease"
        />
      </svg>
      <div class="gauge-value">
        <span class="score" :style="{ color }">{{ score }}</span>
        <span class="label">分</span>
      </div>
    </div>
    <div class="gauge-info">
      <div class="info-item">
        <span class="info-label">行数</span>
        <span class="info-value">{{ info.rows || '-' }}</span>
      </div>
      <div class="info-item">
        <span class="info-label">列数</span>
        <span class="info-value">{{ info.columns || '-' }}</span>
      </div>
      <div class="info-item">
        <span class="info-label">空值率</span>
        <span class="info-value">{{ (info.null_ratio * 100).toFixed(1) }}%</span>
      </div>
    </div>
    <div class="gauge-issues" v-if="info.issues?.length">
      <div v-for="(issue, i) in info.issues" :key="i" class="issue-item">
        <el-icon color="#f59e0b"><WarningFilled /></el-icon>
        <span>{{ issue }}</span>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { WarningFilled } from '@element-plus/icons-vue'

const props = defineProps({
  score: { type: Number, default: 0 },
  info: { type: Object, default: () => ({}) },
})

const circumference = 2 * Math.PI * 52

const offset = computed(() => {
  return circumference - (props.score / 100) * circumference
})

const color = computed(() => {
  if (props.score >= 80) return '#10b981'
  if (props.score >= 60) return '#f59e0b'
  return '#f43f5e'
})
</script>

<style scoped>
.quality-gauge { display: flex; flex-direction: column; align-items: center; padding: 16px; }
.gauge-ring { position: relative; width: 120px; height: 120px; }
.gauge-value { position: absolute; inset: 0; display: flex; flex-direction: column; align-items: center; justify-content: center; }
.score { font-size: 32px; font-weight: 700; line-height: 1; }
.label { font-size: 12px; color: var(--text-secondary, #6b7280); }
.gauge-info { display: flex; gap: 24px; margin-top: 16px; }
.info-item { text-align: center; }
.info-label { display: block; font-size: 11px; color: var(--text-secondary, #6b7280); }
.info-value { display: block; font-size: 16px; font-weight: 600; color: var(--text-primary, #1f2937); }
.gauge-issues { margin-top: 12px; width: 100%; }
.issue-item { display: flex; align-items: center; gap: 6px; font-size: 12px; color: #f59e0b; margin-bottom: 4px; }
</style>
