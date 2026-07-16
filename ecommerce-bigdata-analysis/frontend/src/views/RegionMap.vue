<template>
  <div class="page-layout">
    <header class="pg-header">
      <div>
        <h1 class="pg-title">地域分布分析</h1>
        <p class="pg-desc">查看用户在全国各地区的分布情况，支持省份下钻</p>
      </div>
    </header>

    <section class="content-grid-aside">
      <ChartCard title="全国各省活跃用户" accent="#22d3ee" class="chart-full-h">
        <div ref="mapEl" class="chart-box-lg"></div>
        <div class="map-tip" v-if="currentProvince">
          <span>当前查看：<b>{{ currentProvince }}</b></span>
          <el-button size="small" plain @click="backToChina">返回全国</el-button>
        </div>
      </ChartCard>

      <ChartCard title="活跃用户 TOP10" accent="#fbbf24" class="chart-full-h">
        <div ref="barEl" class="chart-box-lg"></div>
      </ChartCard>
    </section>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import * as echarts from 'echarts'
import { getRegionData } from '@/api'
import ChartCard from '@/components/ChartCard.vue'

const mapEl = ref(null); const barEl = ref(null)
let mapChart, barChart
const regionData = ref({ map: [], city: {}, bar: [] })
const currentProvince = ref('')

function tip(t='shadow') { return { trigger: t, axisPointer: { type: 'shadow' }, backgroundColor: 'rgba(26,34,53,0.9)', borderColor: 'rgba(255,255,255,0.06)', borderWidth: 1, textStyle: { color: '#e2e8f0', fontSize: 12 } } }

function updateMap(data) {
  if (!mapEl.value) return
  mapChart?.dispose(); mapChart = echarts.init(mapEl.value)
  const sorted = [...data].sort((a,b) => b.value - a.value)
  mapChart.setOption({
    tooltip: tip(), grid: { top: 20, left: 80, right: 40, bottom: 50 },
    xAxis: { type: 'category', data: sorted.map(d => d.name), axisLabel: { rotate: 45, fontSize: 10, color: '#64748b' }, axisLine: { lineStyle: { color: 'rgba(255,255,255,0.04)' } } },
    yAxis: { type: 'value', splitLine: { lineStyle: { color: 'rgba(255,255,255,0.03)', type: 'dashed' } }, axisLabel: { color: '#475569', fontSize: 10 } },
    dataZoom: [{ type: 'slider', show: true, start: 0, end: 60, height: 16, bottom: 8, borderColor: 'rgba(255,255,255,0.04)', backgroundColor: 'rgba(255,255,255,0.02)', dataBackground: { lineStyle: { color: 'rgba(255,255,255,0.04)' }, areaStyle: { color: 'rgba(255,255,255,0.02)' } } }],
    series: [{
      type: 'bar', data: sorted.map(d => ({ value: d.value, itemStyle: { color: new echarts.graphic.LinearGradient(0,0,0,1, [{offset:0,color:'#22d3ee'},{offset:1,color:'rgba(34,211,238,0.08)'}]), borderRadius: [4,4,0,0] } })),
      barWidth: '40%', label: { show: true, position: 'top', color: '#94a3b8', fontSize: 10, formatter: p => p.value.toLocaleString() }
    }]
  })
  mapChart.off('click')
  mapChart.on('click', p => {
    if (regionData.value.city[p.name]) {
      currentProvince.value = p.name; drillCity(p.name, regionData.value.city[p.name])
    }
  })
}

function drillCity(province, cities) {
  mapChart.setOption({
    xAxis: { data: cities.map(c => c.name) },
    series: [{ data: cities.map(c => ({ value: c.value, itemStyle: { color: new echarts.graphic.LinearGradient(0,0,0,1, [{offset:0,color:'#fbbf24'},{offset:1,color:'rgba(251,191,36,0.08)'}]), borderRadius: [4,4,0,0] } })) }]
  })
}

function backToChina() { currentProvince.value = ''; updateMap(regionData.value.bar) }

function updateBar(data) {
  if (!barEl.value) return
  barChart?.dispose(); barChart = echarts.init(barEl.value)
  const sorted = [...data].sort((a,b) => b.value - a.value).slice(0,10)
  barChart.setOption({
    tooltip: tip(), grid: { top: 10, left: 60, right: 60, bottom: 20 },
    xAxis: { type: 'value', splitLine: { show: false }, axisLabel: { show: false } },
    yAxis: { type: 'category', data: sorted.map(d => d.name).reverse(), axisLine: { show: false }, axisTick: { show: false }, axisLabel: { color: '#94a3b8', fontSize: 11 } },
    series: [{
      type: 'bar', data: sorted.map(d => d.value).reverse(), barWidth: 16,
      itemStyle: { borderRadius: [0,6,6,0], color: new echarts.graphic.LinearGradient(0,0,1,0, [{offset:0,color:'#fbbf24'},{offset:1,color:'#fb7185'}]) },
      label: { show: true, position: 'right', color: '#fbbf24', fontSize: 11, fontWeight: 600, formatter: p => p.value.toLocaleString() }
    }]
  })
}

async function load() {
  const res = await getRegionData()
  regionData.value = res.data
  updateMap(res.data.bar)
  updateBar(res.data.bar)
}

function resize() { mapChart?.resize(); barChart?.resize() }
onMounted(() => { load(); window.addEventListener('resize', resize) })
onUnmounted(() => { window.removeEventListener('resize', resize); mapChart?.dispose(); barChart?.dispose() })
</script>

<style scoped>
@import './page-shared.css';
.map-tip { display: flex; align-items: center; gap: 10px; padding: 8px 16px; border-top: 1px solid var(--border-subtle); font-size: var(--font-size-sm); color: var(--text-tertiary); }
.map-tip b { color: var(--cyan-400); }
</style>
