<template>
  <!--
    漏斗图 — FunnelChart
    展示转化率递进，支持自定义各阶段颜色
  -->
  <div class="funnel-chart" ref="chartRef"></div>
</template>

<script setup>
import { ref, onMounted, onUnmounted, watch, nextTick, markRaw } from 'vue'
import * as echarts from 'echarts'

const props = defineProps({
  config: { type: Object, default: () => ({}) },
  /** 数据格式：{ stages: [...], values: [...] } 或 [{ name, value }] */
  data: { type: Object, default: () => ({}) },
})

const chartRef = ref(null)
let chartInstance = null

function buildOption() {
  const d = props.data
  if (!d) return {}

  // 兼容两种格式
  let funnelData = d.funnelData
  if (!funnelData && d.stages) {
    funnelData = d.stages.map((name, i) => ({
      name,
      value: (d.values || [])[i] || 0,
    }))
  }
  if (!funnelData || funnelData.length === 0) return {}

  // 默认配色：从青色渐变到玫瑰色
  const defaultColors = ['#06b6d4', '#22d3ee', '#3b82f6', '#8b5cf6', '#a78bfa', '#f472b6', '#f43f5e']

  return {
    tooltip: {
      trigger: 'item',
      formatter: '{b}: {c}',
      backgroundColor: 'rgba(255,255,255,0.9)',
      borderWidth: 0,
      borderRadius: 8,
    },
    series: [
      {
        type: 'funnel',
        left: '15%',
        right: '15%',
        top: 10,
        bottom: 10,
        // 漏斗数据
        data: funnelData,
        // 标签显示名称 + 数值
        label: {
          show: true,
          formatter: '{b}\n{c}',
          fontSize: 12,
          color: '#1f2937',
          fontWeight: 500,
        },
        // 标签线
        labelLine: { length: 10, lineStyle: { width: 1, type: 'solid' } },
        // 每个阶段颜色
        itemStyle: {
          borderWidth: 2,
          borderColor: '#fff',
          color: (params) => defaultColors[params.dataIndex % defaultColors.length],
        },
        // 高亮放大
        emphasis: {
          label: { fontSize: 14, fontWeight: 700 },
          itemStyle: { shadowBlur: 8, shadowColor: 'rgba(0,0,0,0.1)' },
        },
        animationDuration: 600,
        animationEasing: 'cubicOut',
      },
    ],
  }
}

function renderChart() {
  if (!chartRef.value) return
  const option = buildOption()
  if (!option || Object.keys(option).length === 0) return
  nextTick(() => {
    if (!chartInstance) {
      chartInstance = markRaw(echarts.init(chartRef.value))
      window.addEventListener('resize', handleResize)
    }
    chartInstance.setOption(option, true)
    chartInstance.resize()
  })
}

function handleResize() { chartInstance?.resize() }

watch(() => props.data, renderChart, { deep: true })
onMounted(renderChart)
onUnmounted(() => {
  chartInstance?.dispose()
  window.removeEventListener('resize', handleResize)
})
</script>

<style scoped>
.funnel-chart { width: 100%; height: 100%; min-height: 200px; }
</style>
