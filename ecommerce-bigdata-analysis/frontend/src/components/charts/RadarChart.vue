<template>
  <!--
    雷达图 — RadarChart
    用于多维度对比展示，支持圆形/多边形雷达
  -->
  <div class="radar-chart" ref="chartRef"></div>
</template>

<script setup>
import { ref, onMounted, onUnmounted, watch, nextTick, markRaw } from 'vue'
import * as echarts from 'echarts'

const props = defineProps({
  config: { type: Object, default: () => ({}) },
  /** 数据格式：{ indicators: [{ name, max }], values: [...], series: [{ name, value }] } */
  data: { type: Object, default: () => ({}) },
})

const chartRef = ref(null)
let chartInstance = null

function buildOption() {
  const d = props.data
  if (!d || !d.indicators) return {}

  // 支持单组 values 或多组 series
  let radarSeries = d.series
  if (!radarSeries && d.values) {
    radarSeries = [{ name: '', value: d.values }]
  }
  if (!radarSeries || radarSeries.length === 0) return {}

  return {
    tooltip: {
      trigger: 'item',
      backgroundColor: 'rgba(255,255,255,0.9)',
      borderWidth: 0,
      borderRadius: 8,
    },
    legend: radarSeries.length > 1
      ? { bottom: 0, textStyle: { color: '#64748b', fontSize: 12 } }
      : undefined,
    radar: {
      // 雷达维度定义
      indicator: d.indicators.map(ind => ({
        name: ind.name || ind,
        max: ind.max || 100,
      })),
      shape: d.shape || 'circle', // circle 圆形 / polygon 多边形
      splitNumber: 4,
      center: ['50%', '50%'],
      radius: '65%',
      // 轴线样式
      axisName: {
        color: '#64748b',
        fontSize: 12,
        fontWeight: 500,
      },
      // 分割区域颜色
      splitArea: {
        areaStyle: {
          color: ['rgba(6,182,212,0.02)', 'rgba(6,182,212,0.04)', 'rgba(6,182,212,0.06)'],
        },
      },
      // 分割线样式
      splitLine: {
        lineStyle: { color: 'rgba(0,0,0,0.06)' },
      },
      axisLine: {
        lineStyle: { color: 'rgba(0,0,0,0.06)' },
      },
    },
    // 雷达数据 series
    series: radarSeries.map((s, idx) => ({
      name: s.name || '',
      type: 'radar',
      data: [
        {
          value: s.value || [],
          name: s.name || '',
          areaStyle: {
            opacity: 0.15,
            color: idx === 0 ? '#06b6d4' : '#8b5cf6',
          },
        },
      ],
      lineStyle: { width: 2, color: idx === 0 ? '#06b6d4' : '#8b5cf6' },
      symbol: 'circle',
      symbolSize: 6,
      itemStyle: { color: idx === 0 ? '#06b6d4' : '#8b5cf6' },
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
.radar-chart { width: 100%; height: 100%; min-height: 200px; }
</style>
