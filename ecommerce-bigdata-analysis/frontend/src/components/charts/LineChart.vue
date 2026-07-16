<template>
  <!--
    折线图 — LineChart
    基于 ECharts 5，支持多条折线、面积图、数据缩放
    接收通用 config + data 格式，自动转换为 ECharts option
  -->
  <div class="line-chart" ref="chartRef"></div>
</template>

<script setup>
import { ref, onMounted, onUnmounted, watch, nextTick, markRaw } from 'vue'
import * as echarts from 'echarts'

const props = defineProps({
  /** 图表配置（含标题、颜色等） */
  config: { type: Object, default: () => ({}) },
  /** 图表数据：{ x_axis: [...], series: [{ name, data, ... }], area: bool, total_points: number } */
  data: { type: Object, default: () => ({}) },
})

const chartRef = ref(null)
let chartInstance = null

/** 将传入的 config + data 转换为 ECharts option */
function buildOption() {
  const d = props.data
  if (!d || !d.x_axis || !d.series) return {}

  return {
    tooltip: {
      trigger: 'axis',
      backgroundColor: 'rgba(255,255,255,0.9)',
      borderWidth: 0,
      borderRadius: 8,
      boxShadow: '0 4px 12px rgba(0,0,0,0.08)',
    },
    legend: {
      data: d.series.map(s => s.name || ''),
      bottom: 0,
      textStyle: { color: '#64748b', fontSize: 12 },
    },
    grid: {
      left: 50,
      right: 20,
      bottom: 40,
      top: 20,
      containLabel: true,
    },
    // X 轴：类目轴
    xAxis: {
      type: 'category',
      data: d.x_axis,
      axisLine: { lineStyle: { color: '#e5e7eb' } },
      axisLabel: { color: '#94a3b8', fontSize: 11 },
      axisTick: { alignWithLabel: true },
    },
    // Y 轴：数值轴
    yAxis: {
      type: 'value',
      splitLine: {
        lineStyle: { type: 'dashed', color: 'rgba(0,0,0,0.04)' },
      },
      axisLabel: { color: '#94a3b8', fontSize: 11 },
    },
    // 多条折线 series
    series: d.series.map(s => ({
      name: s.name || '',
      type: 'line',
      data: s.data || [],
      smooth: s.smooth !== false, // 默认平滑曲线
      symbol: s.symbol || 'none',
      lineStyle: { width: s.lineWidth || 2.5 },
      // 面积图样式
      areaStyle: d.area
        ? {
            opacity: 0.12,
            color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
              { offset: 0, color: s.color || '#06b6d4' },
              { offset: 1, color: s.color || '#06b6d4', opacity: 0 },
            ]),
          }
        : undefined,
      itemStyle: { color: s.color },
    })),
    // 数据量大时启用区域缩放
    dataZoom: d.total_points > 20
      ? [{ type: 'inside', start: 0, end: 100 }]
      : undefined,
  }
}

/** 渲染图表 */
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

/** 窗口 resize 自适应 */
function handleResize() {
  chartInstance?.resize()
}

watch(() => props.data, renderChart, { deep: true })
onMounted(renderChart)
onUnmounted(() => {
  chartInstance?.dispose()
  window.removeEventListener('resize', handleResize)
})
</script>

<style scoped>
.line-chart {
  width: 100%;
  height: 100%;
  min-height: 200px;
}
</style>
