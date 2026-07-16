<template>
  <!--
    仪表盘 — GaugeChart
    展示单一指标的完成度/达标率
  -->
  <div class="gauge-chart" ref="chartRef"></div>
</template>

<script setup>
import { ref, onMounted, onUnmounted, watch, nextTick, markRaw } from 'vue'
import * as echarts from 'echarts'

const props = defineProps({
  config: { type: Object, default: () => ({}) },
  /** 数据格式：{ value, max, title } */
  data: { type: Object, default: () => ({}) },
})

const chartRef = ref(null)
let chartInstance = null

function buildOption() {
  const d = props.data
  if (!d || d.value === undefined) return {}
  const maxVal = d.max || 100
  const title = d.title || props.config?.title || ''

  return {
    series: [
      {
        type: 'gauge',
        center: ['50%', '55%'],
        radius: '85%',
        min: 0,
        max: maxVal,
        // 仪表盘刻度
        splitNumber: 5,
        axisLine: {
          lineStyle: {
            width: 18,
            // 三段渐变色：绿 → 黄 → 红
            color: [
              [0.3, '#10b981'],
              [0.7, '#f59e0b'],
              [1, '#f43f5e'],
            ],
          },
        },
        // 指针样式
        pointer: {
          width: 4,
          length: '60%',
          itemStyle: { color: '#1f2937' },
        },
        // 刻度标签
        axisLabel: {
          color: '#94a3b8',
          fontSize: 11,
          distance: 20,
        },
        // 刻度线
        axisTick: {
          length: 8,
          lineStyle: { color: '#e5e7eb' },
        },
        // 详细数值显示
        detail: {
          fontSize: 24,
          fontWeight: 700,
          color: '#1f2937',
          formatter: '{value}',
          offsetCenter: [0, '40%'],
        },
        // 标题
        title: {
          offsetCenter: [0, '70%'],
          fontSize: 13,
          color: '#64748b',
        },
        data: [{ value: d.value, name: title }],
        animationDuration: 1200,
        animationEasing: 'bounceOut',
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
.gauge-chart { width: 100%; height: 100%; min-height: 200px; }
</style>
