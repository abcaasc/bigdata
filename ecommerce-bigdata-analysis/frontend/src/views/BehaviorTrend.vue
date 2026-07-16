<template>
  <div class="page-layout">
    <header class="pg-header">
      <div>
        <h1 class="pg-title">行为趋势分析</h1>
        <p class="pg-desc">分析用户在不同时间段的行为变化趋势</p>
      </div>
    </header>

    <section class="filter-bar">
      <div class="filter-item">
        <span class="filter-label">时间范围</span>
        <el-date-picker
          v-model="dateRange"
          type="daterange" range-separator="至"
          start-placeholder="开始" end-placeholder="结束"
          value-format="YYYY-MM-DD" @change="loadData"
        />
      </div>
      <div class="filter-item">
        <span class="filter-label">行为类型</span>
        <el-select v-model="selectedTypes" multiple placeholder="请选择" @change="loadData">
          <el-option label="浏览量" value="浏览量" />
          <el-option label="点击量" value="点击量" />
          <el-option label="加购量" value="加购量" />
          <el-option label="购买量" value="购买量" />
        </el-select>
      </div>
      <div class="filter-item">
        <span class="filter-label">时间粒度</span>
        <el-radio-group v-model="granularity" @change="loadData">
          <el-radio-button value="day">按日</el-radio-button>
          <el-radio-button value="week">按周</el-radio-button>
          <el-radio-button value="month">按月</el-radio-button>
        </el-radio-group>
      </div>
    </section>

    <section class="content-grid-1col">
      <ChartCard title="行为趋势折线图" accent="#22d3ee">
        <div ref="trendEl" class="chart-box-lg"></div>
      </ChartCard>
      <ChartCard title="总体趋势堆叠面积图" accent="#fbbf24">
        <div ref="stackEl" class="chart-box-lg"></div>
      </ChartCard>
    </section>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import * as echarts from 'echarts'
import { getBehaviorTrend } from '@/api'
import ChartCard from '@/components/ChartCard.vue'

const dateRange = ref([])
const selectedTypes = ref(['浏览量', '点击量', '加购量', '购买量'])
const granularity = ref('day')
const trendEl = ref(null); const stackEl = ref(null)
let trendChart, stackChart

const colorMap = { '浏览量': '#22d3ee', '点击量': '#a78bfa', '加购量': '#fbbf24', '购买量': '#34d399' }

function tip() { return { trigger: 'axis', backgroundColor: 'rgba(26,34,53,0.9)', borderColor: 'rgba(255,255,255,0.06)', borderWidth: 1, textStyle: { color: '#e2e8f0', fontSize: 12 } } }

async function loadData() {
  const days = dateRange.value?.length === 2
    ? Math.ceil((new Date(dateRange.value[1]) - new Date(dateRange.value[0])) / 86400000)
    : 7
  const res = await getBehaviorTrend({ days, behavior_types: selectedTypes.value, granularity: granularity.value })
  const d = res.data; const types = selectedTypes.value.length ? selectedTypes.value : Object.keys(colorMap)

  if (trendEl.value) {
    trendChart?.dispose()
    trendChart = echarts.init(trendEl.value)
    trendChart.setOption({
      tooltip: tip(), legend: { data: types, top: 2, itemWidth: 12, itemHeight: 4, textStyle: { color: '#94a3b8', fontSize: 11 } },
      grid: { top: 44, left: 52, right: 18, bottom: 28 },
      xAxis: { type: 'category', data: d.dates, boundaryGap: false, axisLine: { lineStyle: { color: 'rgba(255,255,255,0.04)' } }, axisLabel: { color: '#64748b', fontSize: 11 } },
      yAxis: { type: 'value', splitLine: { lineStyle: { color: 'rgba(255,255,255,0.03)', type: 'dashed' } }, axisLabel: { color: '#475569', fontSize: 10 } },
      series: types.map(t => ({
        name: t, type: 'line', smooth: true, symbol: 'circle', symbolSize: 5,
        lineStyle: { width: 2, color: colorMap[t] }, itemStyle: { color: colorMap[t] },
        areaStyle: { color: new echarts.graphic.LinearGradient(0,0,0,1, [{offset:0,color:colorMap[t]+'22'},{offset:1,color:colorMap[t]+'02'}]) },
        data: d[t] || []
      }))
    })
  }

  if (stackEl.value) {
    stackChart?.dispose()
    stackChart = echarts.init(stackEl.value)
    stackChart.setOption({
      tooltip: tip(), legend: { data: types, top: 2, itemWidth: 12, itemHeight: 4, textStyle: { color: '#94a3b8', fontSize: 11 } },
      grid: { top: 44, left: 52, right: 18, bottom: 28 },
      xAxis: { type: 'category', data: d.dates, boundaryGap: false, axisLine: { lineStyle: { color: 'rgba(255,255,255,0.04)' } }, axisLabel: { color: '#64748b', fontSize: 11 } },
      yAxis: { type: 'value', splitLine: { lineStyle: { color: 'rgba(255,255,255,0.03)', type: 'dashed' } }, axisLabel: { color: '#475569', fontSize: 10 } },
      series: types.map(t => ({
        name: t, type: 'line', stack: '总量', smooth: true, symbol: 'none',
        lineStyle: { width: 1, color: colorMap[t] },
        areaStyle: { color: new echarts.graphic.LinearGradient(0,0,0,1, [{offset:0,color:colorMap[t]+'44'},{offset:1,color:colorMap[t]+'02'}]) },
        data: d[t] || []
      }))
    })
  }
}

function resize() { trendChart?.resize(); stackChart?.resize() }
onMounted(() => { loadData(); window.addEventListener('resize', resize) })
onUnmounted(() => { window.removeEventListener('resize', resize); trendChart?.dispose(); stackChart?.dispose() })
</script>

<style scoped>
@import './page-shared.css';
</style>
