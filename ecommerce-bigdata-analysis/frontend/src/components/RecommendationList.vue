<template>
  <div class="recommendation-list">
    <div v-for="(group, key) in groups" :key="key" class="rec-group">
      <div class="rec-group-header" :class="key">
        <el-tag :type="tagType(key)" size="small">{{ group.label }}</el-tag>
        <span>{{ group.title }}</span>
      </div>
      <el-timeline>
        <el-timeline-item
          v-for="(item, idx) in group.items"
          :key="idx"
          :timestamp="item.reason"
          placement="top"
          :color="timelineColor(key)"
        >
          <div class="rec-item">
            <el-icon :size="16" class="rec-icon"><Check /></el-icon>
            <span>{{ item.action }}</span>
          </div>
        </el-timeline-item>
      </el-timeline>
    </div>
    <el-empty v-if="!recommendations?.length" description="暂无建议" />
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { Check } from '@element-plus/icons-vue'

const props = defineProps({
  recommendations: { type: Array, default: () => [] },
})

const groups = computed(() => {
  const map = {
    high: { items: [], label: '紧急', title: '需立即处理' },
    medium: { items: [], label: '重要', title: '本周内跟进' },
    low: { items: [], label: '建议', title: '持续改进' },
  }
  props.recommendations.forEach((r) => {
    if (map[r.priority]) map[r.priority].items.push(r)
  })
  return map
})

function tagType(p) {
  return { high: 'danger', medium: 'warning', low: 'info' }[p] || 'info'
}
function timelineColor(p) {
  return { high: '#f43f5e', medium: '#f59e0b', low: '#06b6d4' }[p] || '#d1d5db'
}
</script>

<style scoped>
.rec-group { margin-bottom: 24px; }
.rec-group-header { display: flex; align-items: center; gap: 8px; margin-bottom: 8px; font-weight: 600; font-size: 14px; }
.rec-group-header.high { color: #f43f5e; }
.rec-group-header.medium { color: #f59e0b; }
.rec-group-header.low { color: #06b6d4; }
.rec-item { display: flex; align-items: flex-start; gap: 8px; font-size: 14px; color: var(--text-primary, #1f2937); }
.rec-icon { flex-shrink: 0; margin-top: 2px; color: var(--color-primary, #22d3ee); }
</style>
