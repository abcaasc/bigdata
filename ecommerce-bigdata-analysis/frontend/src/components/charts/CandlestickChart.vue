<template>
  <!--
    K线图（蜡烛图）— CandlestickChart
    展示股票/金融数据的开盘、收盘、最高、最低
  -->
  <div class="candlestick-chart" ref="chartRef"></div>
</template>

<script setup>
import { ref, onMounted, onUnmounted, watch, nextTick, markRaw } from 'vue'
import * as echarts from 'echarts'

const props = defineProps({
  config: { type: Object, default: () => ({}) },
  /** 数据格式：{ data: [{ date, open, close, low, high, volume }] } */
  data: { type: Object, default: () => ({}) },
})

const chartRef = ref(null)
let chartInstance = null

function buildOption() {
  const d = props.data
  if (!d || !d.data) return {}
  const rawData = d.data
  if (!rawData.length) return {}

  // 提取日期和 OHLC 数据
  const dates = rawData.map(item => item.date || item.time)
  const ohlcData = rawData.map(item => [item.open, item.close, item.low, item.high])

  return {
    tooltip: {
      trigger: 'axis',
      axisPointer: { type: 'cross' },
      backgroundColor: 'rgba(255,255,255,0.9)',
      borderWidth: 0,
      borderRadius: 8,
    },
    grid: {
      left: 50,
      right: 20,
      bottom: 30,
      top: 20,
    },
    // X 轴：日期类目
    xAxis: {
      type: 'category',
      data: dates,
      axisLine: { lineStyle: { color: '#e5e7eb' } },
      axisLabel: { color: '#94a3b8', fontSize: 11, rotate: dates.length > 20 ? 45 : 0 },
    },
    // Y 轴：数值轴，自动缩放
    yAxis: {
      type: 'value',
      scale: true,
      splitLine: { lineStyle: { type: 'dashed', color: 'rgba(0,0,0,0.04)' } },
      axisLabel: { color: '#94a3b8', fontSize: 11 },
    },
    series: [
      {
        type: 'candlestick',
        data: ohlcData,
        // 上涨红色，下跌绿色（中国股市惯例）
        itemStyle: {
          color: '#f43f5e',       // 阳线（涨）
          color0: '#10b981',      // 阴线（跌）
          borderColor: '#f43f5e',
          borderColor0: '#10b981',
        },
        emphasis: {
          itemStyle: { shadowBlur: 8, shadowColor: 'rgba(0,0,0,0.1)' },
        },
      },
    ],
    // 数据量大时启用区域缩放
    dataZoom: dates.length > 30
      ? [
          { type: 'inside', start: 0, end: 100 },
          { type: 'slider', start: 0, end: 100, bottom: 0, height: 20 },
        ]
      : undefined,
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
.candlestick-chart { width: 100%; height: 100%; min-height: 200px; }
</style>
