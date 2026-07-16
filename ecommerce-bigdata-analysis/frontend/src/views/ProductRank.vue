<template>
  <div class="page-layout">
    <header class="pg-header">
      <div>
        <h1 class="pg-title">商品热度排行榜</h1>
        <p class="pg-desc">基于用户行为数据计算商品热度，展示 TOP20 热门商品</p>
      </div>
    </header>

    <section class="filter-bar">
      <div class="filter-item">
        <span class="filter-label">品类筛选</span>
        <el-select v-model="selectedCategory" placeholder="全部分类" @change="loadData">
          <el-option label="全部分类" value="all" />
          <el-option label="手机数码" value="phone" />
          <el-option label="电脑办公" value="computer" />
          <el-option label="家用电器" value="appliance" />
          <el-option label="服饰鞋包" value="clothing" />
          <el-option label="美妆个护" value="beauty" />
        </el-select>
      </div>
    </section>

    <section class="content-grid-2col">
      <ChartCard title="商品热度 TOP20" accent="#fbbf24" class="chart-full-h">
        <div ref="barEl" class="chart-box-lg"></div>
      </ChartCard>

      <ChartCard title="排行榜详情" accent="#22d3ee" class="chart-full-h">
        <el-table :data="productList" stripe size="small" max-height="420" style="width:100%">
          <el-table-column type="index" label="排名" width="60" align="center">
            <template #default="{ $index }">
              <span :class="['rank-badge', $index < 3 ? 'top' : '']">{{ $index + 1 }}</span>
            </template>
          </el-table-column>
          <el-table-column prop="name" label="商品名称" min-width="160" />
          <el-table-column prop="heat" label="热度值" width="110" align="center">
            <template #default="{ row }"><span class="text-accent">{{ row.heat.toLocaleString() }}</span></template>
          </el-table-column>
          <el-table-column prop="views" label="浏览量" width="100" align="center" />
          <el-table-column prop="purchases" label="购买量" width="90" align="center" />
          <el-table-column label="转化率" width="90" align="center">
            <template #default="{ row }"><span class="text-cyan">{{ (row.purchases / row.views * 100).toFixed(2) }}%</span></template>
          </el-table-column>
        </el-table>
      </ChartCard>
    </section>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import * as echarts from 'echarts'
import { getProductRank } from '@/api'
import ChartCard from '@/components/ChartCard.vue'

const selectedCategory = ref('all')
const productList = ref([])
const barEl = ref(null)
let barChart

function tip() { return { trigger: 'axis', axisPointer: { type: 'shadow' }, backgroundColor: 'rgba(26,34,53,0.9)', borderColor: 'rgba(255,255,255,0.06)', borderWidth: 1, textStyle: { color: '#e2e8f0', fontSize: 12 } } }

async function loadData() {
  const res = await getProductRank({ category: selectedCategory.value })
  productList.value = res.data
  const sorted = [...res.data].sort((a, b) => b.heat - a.heat).slice(0, 20)
  if (!barEl.value) return
  barChart?.dispose()
  barChart = echarts.init(barEl.value)
  barChart.setOption({
    tooltip: tip(), grid: { top: 10, left: 120, right: 60, bottom: 20 },
    xAxis: { type: 'value', splitLine: { show: false }, axisLabel: { show: false } },
    yAxis: { type: 'category', data: sorted.map(d => d.name.length > 8 ? d.name.slice(0,8)+'…' : d.name).reverse(), axisLine: { show: false }, axisTick: { show: false }, axisLabel: { color: '#94a3b8', fontSize: 11 } },
    series: [{
      type: 'bar', data: sorted.map((d,i) => ({ value: d.heat, itemStyle: { color: new echarts.graphic.LinearGradient(0,0,1,0, [{offset:0,color:i<3?'#fbbf24':'#22d3ee'},{offset:1,color:i<3?'#fb7185':'#a78bfa'}]), borderRadius: [0,6,6,0] } })).reverse(),
      barWidth: 14, label: { show: true, position: 'right', color: '#94a3b8', fontSize: 10, formatter: p => p.value.toLocaleString() }
    }]
  })
}

function resize() { barChart?.resize() }
onMounted(() => { loadData(); window.addEventListener('resize', resize) })
onUnmounted(() => { window.removeEventListener('resize', resize); barChart?.dispose() })
</script>

<style scoped>
@import './page-shared.css';
.rank-badge { display: inline-flex; width: 26px; height: 26px; border-radius: 50%; align-items: center; justify-content: center; background: rgba(255,255,255,0.04); color: var(--text-tertiary); font-weight: 700; font-size: 12px; }
.rank-badge.top { background: var(--gradient-warm); color: var(--text-inverse); }
.text-accent { color: var(--amber-400); font-weight: 600; }
.text-cyan { color: var(--cyan-400); }
</style>
