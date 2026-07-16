<template>
  <!--
    饼图 — PieChart
    支持环形图/饼图、标签格式化、选中高亮
  -->
  <div class="pie-chart" ref="chartRef"></div>
</template>

<script setup>
import { ref, onMounted, onUnmounted, watch, nextTick, markRaw } from 'vue'
import * as echarts from 'echarts'

const props = defineProps({
  config: { type: Object, default: () => ({}) },
  /** 数据格式：{ categories: [...], values: [...] } 或 [{ name, value }] */
  data: { type: Object, default: () => ({}) },
})

const chartRef = ref(null)
let chartInstance = null

function buildOption() {
  const d = props.data
  if (!d) return {}

  // 兼容两种数据格式：categories+values 或直接传入 pieData
  let pieData = d.pieData
  if (!pieData && d.categories) {
    pieData = d.categories.map((name, i) => ({
      name,
      value: (d.values || [])[i] || 0,
    }))
  }
  if (!pieData || pieData.length === 0) return {}

  const isDonut = d.donut !== false // 默认环形图

  return {
    tooltip: {
      trigger: 'item',
      formatter: '{b}: {c} ({d}%)',
      backgroundColor: 'rgba(255,255,255,0.9)',
      borderWidth: 0,
      borderRadius: 8,
    },
    legend: {
      orient: 'vertical',
      right: 10,
      top: 'center',
      textStyle: { color: '#64748b', fontSize: 12 },
    },
    series: [
      {
        type: 'pie',
        // 环形图内外半径
        radius: isDonut ? ['35%', '60%'] : ['0%', '60%'],
        center: ['45%', '50%'],
        data: pieData,
        // 标签显示百分比
        label: {
          show: true,
          formatter: '{b}\n{d}%',
          fontSize: 11,
          color: '#64748b',
        },
        // 选中高亮效果
        emphasis: {
          itemStyle: {
            shadowBlur: 10,
            shadowOffsetX: 0,
            shadowColor: 'rgba(0,0,0,0.15)',
          },
          label: { fontSize: 13, fontWeight: 700 },
        },
        // 平滑动画
        animationType: 'expansion',
        animationDuration: 800,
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
.pie-chart { width: 100%; height: 100%; min-height: 200px; }
</style>
