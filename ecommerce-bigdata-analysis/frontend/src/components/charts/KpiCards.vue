<template>
  <!-- KPI 卡片组 — 单个卡片，一行显示 -->
  <div class="kpi-single" v-if="singleCard">
    <div class="kpi-label2">{{ singleCard.label }}</div>
    <div class="kpi-value2">
      {{ formatNumber(singleCard.value) }}
      <span class="kpi-delta2" v-if="singleCard.delta !== undefined && singleCard.delta !== null"
        :class="{ up: Number(singleCard.delta) > 0, down: Number(singleCard.delta) < 0 }">
        <el-icon v-if="Number(singleCard.delta) > 0" :size="12"><Top /></el-icon>
        <el-icon v-else-if="Number(singleCard.delta) < 0" :size="12"><Bottom /></el-icon>
        {{ Math.abs(Number(singleCard.delta)).toFixed(1) }}%
      </span>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { Top, Bottom } from '@element-plus/icons-vue'

const props = defineProps({
  /** 图表配置（预留，暂未使用） */
  config: { type: Object, default: () => ({}) },
  /** KPI 数据，支持两种格式：
   *  { cards: [{ label, value, delta, prefix, suffix }] }
   *  或直接传入数组 [{ label, value, ... }]
   */
  data: { type: [Object, Array], default: () => ({}) },
})

/** 取第一个卡片 */
const singleCard = computed(() => {
  if (Array.isArray(props.data) && props.data.length > 0) return props.data[0]
  if (props.data?.cards?.length > 0) return props.data.cards[0]
  if (props.data?.single) return props.data.single
  return null
})

/**
 * 格式化数字：大于1万显示为"x.x万"
 * @param {number|string} val - 原始数值
 * @returns {string} 格式化后的显示文本
 */
function formatNumber(val) {
  const num = Number(val)
  if (isNaN(num)) return val ?? '-'
  if (num >= 10000) {
    return (num / 10000).toFixed(1) + '万'
  }
  return num.toLocaleString()
}
</script>

<style scoped>
.kpi-single {
  display: flex;
  flex-direction: column;
  justify-content: center;
  height: 100%;
}
.kpi-label2 { font-size:12px; color:#64748b; font-weight:500; margin-bottom:4px }
.kpi-value2 { font-size:22px; font-weight:700; color:#0f172a; display:flex; align-items:center; gap:8px }
.kpi-delta2 { font-size:12px; font-weight:600; padding:1px 6px; border-radius:4px; display:inline-flex; align-items:center; gap:2px }
.kpi-delta2.up { color:#10b981; background:rgba(16,185,129,0.08) }
.kpi-delta2.down { color:#f43f5e; background:rgba(244,63,94,0.08) }
</style>
