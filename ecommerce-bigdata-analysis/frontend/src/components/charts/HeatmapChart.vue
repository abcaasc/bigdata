<template>
  <!--
    热力图 — HeatmapChart
    展示矩阵数据的密度分布，常用于相关性分析
  -->
  <div class="heatmap-chart" ref="chartRef"></div>
</template>

<script setup>
import { ref, onMounted, onUnmounted, watch, nextTick, markRaw } from 'vue'
import * as echarts from 'echarts'

const props = defineProps({
  config: { type: Object, default: () => ({}) },
  /** 数据格式：{ fields: [...], data: [[col1, col2, value], ...] } */
  data: { type: Object, default: () => ({}) },
})

const chartRef = ref(null)
let chartInstance = null

function buildOption() {
  const d = props.data
  if (!d) return {}

  // 支持两种数据格式：
  // 格式A: { days, hours, values } — 用户活跃时段热力图（后端标准）
  // 格式B: { fields, data: [[col1,col2,val],...] } — 通用相关性矩阵
  let xData, yData, heatData, minVal, maxVal

  if (d.days && d.hours && d.values) {
    // 格式A: 用户活跃时段热力图
    yData = d.days
    xData = d.hours
    heatData = []
    d.values.forEach((row, dayIdx) => {
      row.forEach((val, hourIdx) => {
        heatData.push([hourIdx, dayIdx, val])
      })
    })
    minVal = d.min_value ?? 0
    maxVal = d.max_value ?? 4000
  } else if (d.fields && d.data) {
    // 格式B: 通用相关性矩阵
    xData = d.fields
    yData = d.fields
    heatData = d.data
    minVal = d.min ?? -1
    maxVal = d.max ?? 1
  } else {
    return {}
  }

  return {
    tooltip: {
      position: 'top',
      formatter: (p) => `${yData[p.value[1]]} ${xData[p.value[0]]}: ${p.value[2].toLocaleString()}`,
      backgroundColor: 'rgba(255,255,255,0.9)',
      borderWidth: 0,
      borderRadius: 8,
    },
    grid: {
      left: 60,
      right: 60,
      top: 20,
      bottom: 60,
    },
    xAxis: {
      type: 'category',
      data: xData,
      splitArea: { show: true },
      axisLabel: { color: '#64748b', fontSize: 10, rotate: xData.length > 12 ? 45 : 0 },
    },
    yAxis: {
      type: 'category',
      data: yData,
      splitArea: { show: true },
      axisLabel: { color: '#64748b', fontSize: 11 },
    },
    visualMap: {
      min: minVal,
      max: maxVal,
      calculable: true,
      orient: 'horizontal',
      left: 'center',
      bottom: 0,
      inRange: {
        color: ['#0b3d91', '#1e88e5', '#64b5f6', '#bbdefb', '#ffffff', '#ffcc80', '#fb8c00', '#e65100'],
      },
      textStyle: { color: '#64748b', fontSize: 11 },
    },
    series: [
      {
        type: 'heatmap',
        data: heatData,
        label: {
          show: xData.length <= 12 && yData.length <= 7,
          formatter: (p) => Math.round(p.value[2]).toLocaleString(),
          fontSize: 9,
          color: '#1f2937',
        },
        emphasis: {
          itemStyle: { shadowBlur: 10, shadowColor: 'rgba(0,0,0,0.15)' },
        },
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
.heatmap-chart { width: 100%; height: 100%; min-height: 200px; }
</style>
