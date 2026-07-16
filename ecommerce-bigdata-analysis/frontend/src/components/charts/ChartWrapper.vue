<template>
  <div class="chart-wrapper" ref="wrapperRef">
    <div class="chart-title" v-if="config?.title">
      <span>{{ config.title }}</span>
    </div>

    <!-- 加载状态：骨架屏 -->
    <div v-if="loading" class="chart-body">
      <div class="skeleton-loading"></div>
    </div>

    <!-- 错误状态 -->
    <div v-else-if="error" class="chart-body">
      <div class="chart-error">
        <el-icon :size="24"><WarningFilled /></el-icon>
        <span>{{ error }}</span>
        <el-button size="small" @click="$emit('retry')" style="margin-left: 8px;">重试</el-button>
      </div>
    </div>

    <!-- 空数据状态 -->
    <div v-else-if="!data || isEmpty(data)" class="chart-body">
      <div class="chart-empty">
        <el-icon :size="24"><InfoFilled /></el-icon>
        <span>暂无数据</span>
      </div>
    </div>

    <!-- 正常渲染：懒加载子图表组件 -->
    <div v-else class="chart-body">
      <Suspense>
        <component :is="DynamicChart" :config="config" :data="data" />
        <template #fallback>
          <div class="skeleton-loading" />
        </template>
      </Suspense>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, defineAsyncComponent, onMounted, onUnmounted, watch } from 'vue'
import { WarningFilled, InfoFilled, Warning } from '@element-plus/icons-vue'

// 所有图表子组件均通过 defineAsyncComponent 懒加载
const chartComponents = {
  kpi_cards: defineAsyncComponent(() => import('./KpiCards.vue')),
  line: defineAsyncComponent(() => import('./LineChart.vue')),
  bar: defineAsyncComponent(() => import('./BarChart.vue')),
  pie: defineAsyncComponent(() => import('./PieChart.vue')),
  funnel: defineAsyncComponent(() => import('./FunnelChart.vue')),
  radar: defineAsyncComponent(() => import('./RadarChart.vue')),
  gauge: defineAsyncComponent(() => import('./GaugeChart.vue')),
  heatmap: defineAsyncComponent(() => import('./HeatmapChart.vue')),
  scatter: defineAsyncComponent(() => import('./ScatterChart.vue')),
  candlestick: defineAsyncComponent(() => import('./CandlestickChart.vue')),
  table: defineAsyncComponent(() => import('./DataTable.vue')),
}

const props = defineProps({
  config: { type: Object, default: () => ({}) },
  data: { type: [Object, Array], default: () => null },
  loading: { type: Boolean, default: false },
})

defineEmits(['retry'])

const wrapperRef = ref(null)
const error = ref('')

const DynamicChart = computed(() => {
  return chartComponents[props.config.chart_type] || null
})

function isEmpty(d) {
  if (d === null || d === undefined) return true
  if (Array.isArray(d)) return d.length === 0
  if (typeof d === 'object') return Object.keys(d).length === 0
  return false
}

watch(() => props.data, () => { error.value = '' }, { deep: true })
</script>

<style scoped>
.chart-wrapper {
  width: 100%;
  height: 100%;
  display: flex;
  flex-direction: column;
  animation: chartFadeIn 0.4s ease;
}

.chart-title {
  font-size: var(--font-size-base, 14px);
  font-weight: 600;
  color: var(--text-primary);
  margin-bottom: 8px;
  flex-shrink: 0;
}

.chart-body {
  flex: 1;
  min-height: 0;
}

@keyframes chartFadeIn {
  from { opacity: 0; transform: translateY(6px); }
  to { opacity: 1; transform: translateY(0); }
}
</style>
