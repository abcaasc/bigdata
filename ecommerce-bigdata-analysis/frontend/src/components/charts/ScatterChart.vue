<template>
  <!--
    散点图 — ScatterChart
    展示两个变量的分布关系，支持多系列、气泡图
  -->
  <div class="scatter-chart" ref="chartRef"></div>
</template>

<script setup>
import { ref, onMounted, onUnmounted, watch, nextTick, markRaw } from 'vue'
import * as echarts from 'echarts'

const props = defineProps({
  config: { type: Object, default: () => ({}) },
  /** 数据格式：{ series: [{ name, data: [[x,y] 或 [x,y,size]] }], xLabel, yLabel } */
  data: { type: Object, default: () => ({}) },
})

const chartRef = ref(null)
let chartInstance = null

function buildOption() {
  const d = props.data
  if (!d || !d.series) return {}

  return {
    tooltip: {
      trigger: 'item',
      formatter: (p) => {
        const val = p.data
        return `${p.seriesName}<br/>${d.xLabel || 'X'}: ${val[0]}<br/>${d.yLabel || 'Y'}: ${val[1]}${val[2] ? '<br/>Size: ' + val[2] : ''}`
      },
      backgroundColor: 'rgba(255,255,255,0.9)',
      borderWidth: 0,
      borderRadius: 8,
    },
    legend: d.series.length > 1
      ? { bottom: 0, textStyle: { color: '#64748b', fontSize: 12 } }
      : undefined,
    grid: {
      left: 50,
      right: 20,
      bottom: d.series.length > 1 ? 40 : 30,
      top: 20,
      containLabel: true,
    },
    xAxis: {
      type: 'value',
      name: d.xLabel || '',
      nameTextStyle: { color: '#64748b', fontSize: 11 },
      splitLine: { lineStyle: { type: 'dashed', color: 'rgba(0,0,0,0.04)' } },
      axisLabel: { color: '#94a3b8', fontSize: 11 },
    },
    yAxis: {
      type: 'value',
      name: d.yLabel || '',
      nameTextStyle: { color: '#64748b', fontSize: 11 },
      splitLine: { lineStyle: { type: 'dashed', color: 'rgba(0,0,0,0.04)' } },
      axisLabel: { color: '#94a3b8', fontSize: 11 },
    },
    series: d.series.map((s, idx) => ({
      name: s.name || '',
      type: 'scatter',
      data: s.data || [],
      // 气泡图：使用第三个维度控制散点大小
      symbolSize: (val) => {
        if (val[2] !== undefined) {
          return Math.max(4, Math.min(40, val[2] / 10))
        }
        return 10
      },
      itemStyle: {
        color: s.color || ['#06b6d4', '#8b5cf6', '#f59e0b', '#f43f5e'][idx % 4],
        opacity: 0.75,
        shadowBlur: 4,
        shadowColor: 'rgba(0,0,0,0.08)',
      },
      emphasis: {
        itemStyle: { opacity: 1, shadowBlur: 10 },
      },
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
.scatter-chart { width: 100%; height: 100%; min-height: 200px; }
</style>
