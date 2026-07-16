<template>
  <!--
    柱状图 — BarChart
    支持垂直/水平柱状图、多系列堆叠、渐变色
  -->
  <div class="bar-chart" ref="chartRef"></div>
</template>

<script setup>
import { ref, onMounted, onUnmounted, watch, nextTick, markRaw } from 'vue'
import * as echarts from 'echarts'

const props = defineProps({
  config: { type: Object, default: () => ({}) },
  /** 数据格式：{ categories: [...], series: [{ name, data }], horizontal: bool } */
  data: { type: Object, default: () => ({}) },
})

const chartRef = ref(null)
let chartInstance = null

function buildOption() {
  const d = props.data
  if (!d || !d.categories) return {}
  const isHorizontal = d.horizontal === true

  return {
    tooltip: {
      trigger: 'axis',
      axisPointer: { type: 'shadow' },
      backgroundColor: 'rgba(255,255,255,0.9)',
      borderWidth: 0,
      borderRadius: 8,
    },
    legend: d.series?.length > 1
      ? { bottom: 0, textStyle: { color: '#64748b', fontSize: 12 } }
      : undefined,
    grid: {
      left: isHorizontal ? 80 : 50,
      right: 20,
      bottom: d.series?.length > 1 ? 40 : 30,
      top: 20,
      containLabel: true,
    },
    // X/Y 轴根据 horizontal 切换
    xAxis: isHorizontal
      ? { type: 'value', splitLine: { lineStyle: { type: 'dashed', color: 'rgba(0,0,0,0.04)' } }, axisLabel: { color: '#94a3b8', fontSize: 11 } }
      : { type: 'category', data: d.categories, axisLine: { lineStyle: { color: '#e5e7eb' } }, axisLabel: { color: '#94a3b8', fontSize: 11 } },
    yAxis: isHorizontal
      ? { type: 'category', data: d.categories, axisLine: { lineStyle: { color: '#e5e7eb' } }, axisLabel: { color: '#94a3b8', fontSize: 11 } }
      : { type: 'value', splitLine: { lineStyle: { type: 'dashed', color: 'rgba(0,0,0,0.04)' } }, axisLabel: { color: '#94a3b8', fontSize: 11 } },
    // 柱状图 series
    series: (d.series || [{ name: '', data: d.values || [] }]).map(s => ({
      name: s.name || '',
      type: 'bar',
      data: s.data || [],
      barMaxWidth: isHorizontal ? 20 : 40,
      // 圆角与渐变色
      itemStyle: {
        borderRadius: isHorizontal ? [0, 4, 4, 0] : [4, 4, 0, 0],
        color: s.color || new echarts.graphic.LinearGradient(0, 0, 0, 1, [
          { offset: 0, color: '#06b6d4' },
          { offset: 1, color: '#3b82f6' },
        ]),
      },
      // 堆叠支持
      stack: s.stack || undefined,
    })),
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
.bar-chart { width: 100%; height: 100%; min-height: 200px; }
</style>
