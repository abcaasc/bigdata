<template>
  <div class="page-layout">
    <header class="pg-header">
      <div>
        <h1 class="pg-title">转化漏斗分析</h1>
        <p class="pg-desc">追踪用户从访问到支付完成的各阶段转化情况</p>
      </div>
    </header>

    <section class="filter-bar">
      <div class="filter-item">
        <span class="filter-label">品类维度</span>
        <el-select v-model="selectedCategory" placeholder="全部分类" @change="loadData">
          <el-option label="全部分类" value="all" />
          <el-option label="手机数码" value="phone" />
          <el-option label="电脑办公" value="computer" />
          <el-option label="家用电器" value="appliance" />
          <el-option label="服饰鞋包" value="clothing" />
        </el-select>
      </div>
      <div class="filter-item">
        <span class="filter-label">时间范围</span>
        <el-date-picker v-model="dateRange" type="daterange" range-separator="至" start-placeholder="开始" end-placeholder="结束" value-format="YYYY-MM-DD" @change="loadData" />
      </div>
    </section>

    <section class="content-grid-aside">
      <ChartCard title="转化漏斗图" accent="#fb7185" class="chart-full-h">
        <div ref="funnelEl" class="chart-box-lg"></div>
      </ChartCard>

      <ChartCard title="各阶段转化率" accent="#fbbf24" class="chart-full-h">
        <div class="rate-list">
          <div class="rate-item" v-for="(item, i) in funnelData" :key="i">
            <div class="rate-head">
              <span class="rate-name">{{ item.name }}</span>
              <span class="rate-val">{{ item.value.toLocaleString() }}</span>
            </div>
            <div class="rate-bar-track">
              <div class="rate-bar-fill" :style="{ width: (item.value / maxVal * 100) + '%', background: barColors[i] }"></div>
            </div>
            <div class="rate-pct" v-if="i > 0">阶段转化：{{ (item.value / funnelData[i-1].value * 100).toFixed(1) }}%</div>
            <div class="rate-pct total">总转化：{{ (item.value / funnelData[0].value * 100).toFixed(1) }}%</div>
          </div>
        </div>
      </ChartCard>
    </section>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import * as echarts from 'echarts'
import { getFunnelData } from '@/api'
import ChartCard from '@/components/ChartCard.vue'

const selectedCategory = ref('all')
const dateRange = ref([])
const funnelData = ref([])
const funnelEl = ref(null)
let funnelChart

const barColors = ['#fbbf24','#fb7185','#a78bfa','#22d3ee']
const maxVal = computed(() => funnelData.value[0]?.value || 1)

function tip() { return { trigger: 'item', backgroundColor: 'rgba(26,34,53,0.9)', borderColor: 'rgba(255,255,255,0.06)', borderWidth: 1, textStyle: { color: '#e2e8f0', fontSize: 12 } } }

async function loadData() {
  const res = await getFunnelData({ category: selectedCategory.value, start_date: dateRange.value?.[0]||'', end_date: dateRange.value?.[1]||'' })
  funnelData.value = res.data
  if (!funnelEl.value) return
  funnelChart?.dispose(); funnelChart = echarts.init(funnelEl.value)
  funnelChart.setOption({
    tooltip: { ...tip(), formatter: p => {
      const cur = p.data.value; const prev = res.data[Math.max(0,p.dataIndex-1)]?.value || cur
      return `<b>${p.name}</b><br/>用户数: ${cur.toLocaleString()}<br/>阶段转化: ${(cur/prev*100).toFixed(1)}%<br/>总转化: ${(cur/res.data[0].value*100).toFixed(1)}%`
    }},
    series: [{
      type: 'funnel', left: '10%', right: '14%', top: 24, bottom: 24, minSize: '10%', maxSize: '100%', sort: 'descending', gap: 6,
      label: { show: true, position: 'inside', formatter: p => `${p.name}\n${p.value.toLocaleString()}`, color: '#0b101f', fontWeight: 700, fontSize: 12 },
      itemStyle: { borderColor: '#0b101f', borderWidth: 3 },
      data: res.data.map((x,i) => ({ ...x, itemStyle: { color: barColors[i] } }))
    }]
  })
}

function resize() { funnelChart?.resize() }
onMounted(() => { loadData(); window.addEventListener('resize', resize) })
onUnmounted(() => { window.removeEventListener('resize', resize); funnelChart?.dispose() })
</script>

<style scoped>
@import './page-shared.css';
.rate-list { padding: 8px 4px; display: flex; flex-direction: column; gap: 18px; }
.rate-item { padding: 6px 0; }
.rate-head { display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px; }
.rate-name { color: var(--text-primary); font-weight: 600; font-size: var(--font-size-base); }
.rate-val { color: var(--amber-400); font-weight: 700; font-size: var(--font-size-lg); font-family: var(--font-mono); }
.rate-bar-track { height: 8px; background: rgba(255,255,255,0.03); border-radius: 4px; overflow: hidden; margin-bottom: 4px; }
.rate-bar-fill { height: 100%; border-radius: 4px; transition: width 0.6s var(--ease-out); }
.rate-pct { font-size: var(--font-size-xs); color: var(--text-tertiary); margin-top: 2px; }
.rate-pct.total { color: var(--cyan-400); }
</style>
