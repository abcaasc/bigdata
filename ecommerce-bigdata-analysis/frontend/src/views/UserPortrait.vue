<template>
  <div class="page-layout">
    <header class="pg-header">
      <div>
        <h1 class="pg-title">用户画像分析</h1>
        <p class="pg-desc">多维度展示用户特征分布与行为标签</p>
      </div>
    </header>

    <section class="content-grid-2col">
      <ChartCard title="用户分类占比" accent="#fbbf24" class="chart-full-h">
        <div ref="pieEl" class="chart-box"></div>
      </ChartCard>
      <ChartCard title="用户行为特征" accent="#22d3ee" class="chart-full-h">
        <div ref="radarEl" class="chart-box"></div>
      </ChartCard>
    </section>

    <section class="content-grid-2col">
      <ChartCard title="用户标签云" accent="#a78bfa" class="chart-full-h">
        <div class="tag-cloud">
          <span v-for="(tag, i) in tagCloud" :key="i" class="tag-item"
                :style="{ fontSize: tag.size+'px', color: tag.color, animationDelay: i*0.08+'s' }">{{ tag.name }}</span>
        </div>
      </ChartCard>
      <ChartCard title="用户列表" accent="#34d399" class="chart-full-h">
        <el-table :data="userList" stripe size="small" max-height="280" style="width:100%">
          <el-table-column prop="name" label="用户名" width="90" />
          <el-table-column prop="age" label="年龄" width="55" />
          <el-table-column prop="gender" label="性别" width="55" />
          <el-table-column prop="city" label="城市" width="80" />
          <el-table-column prop="level" label="等级" width="70">
            <template #default="{ row }"><el-tag :type="tagType(row.level)" size="small">{{ row.level }}</el-tag></template>
          </el-table-column>
          <el-table-column prop="total_spent" label="消费" width="90">
            <template #default="{ row }">¥{{ row.total_spent.toLocaleString() }}</template>
          </el-table-column>
        </el-table>
      </ChartCard>
    </section>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import * as echarts from 'echarts'
import { getUserPortrait } from '@/api'
import ChartCard from '@/components/ChartCard.vue'

const pieEl = ref(null); const radarEl = ref(null)
let pieChart, radarChart
const data = ref({ distribution: [], radar: { indicators: [], value: [] }, tags: [], users: [] })

const tagCloud = computed(() => data.value.tags.map((n, i) => ({ name: n, size: 14 + Math.random() * 16, color: ['#fbbf24','#22d3ee','#fb7185','#34d399','#a78bfa','#f59e0b','#60a5fa','#34d399'][i%8] })))
const userList = computed(() => data.value.users)
function tagType(l) { return { '普通':'info','白银':'','黄金':'warning','钻石':'danger','至尊':'success' }[l] || 'info' }

function tip(t='item') { return { trigger: t, backgroundColor: 'rgba(26,34,53,0.9)', borderColor: 'rgba(255,255,255,0.06)', borderWidth: 1, textStyle: { color: '#e2e8f0', fontSize: 12 } } }

async function load() {
  const res = await getUserPortrait()
  data.value = res.data
  const d = res.data
  if (pieEl.value) {
    pieChart?.dispose(); pieChart = echarts.init(pieEl.value)
    pieChart.setOption({
      tooltip: tip(), series: [{ type: 'pie', radius: ['38%','68%'], center: ['50%','55%'], roseType: 'area', itemStyle: { borderRadius: 6, borderColor: '#0b101f', borderWidth: 2 }, label: { formatter: '{b}\n{d}%', color: '#94a3b8', fontSize: 11 }, data: d.distribution.map((x,i) => ({ ...x, itemStyle: { color: ['#22d3ee','#a78bfa','#fbbf24','#fb7185','#34d399'][i] } })) }]
    })
  }
  if (radarEl.value) {
    radarChart?.dispose(); radarChart = echarts.init(radarEl.value)
    radarChart.setOption({
      tooltip: tip(), radar: { indicator: d.radar.indicators, radius: '65%', center: ['50%','55%'], shape: 'circle', axisName: { color: '#94a3b8', fontSize: 11 }, splitArea: { areaStyle: { color: ['rgba(34,211,238,0.02)','rgba(34,211,238,0.05)'] } }, axisLine: { lineStyle: { color: 'rgba(255,255,255,0.06)' } } },
      series: [{ type: 'radar', data: [{ value: d.radar.value, name: '特征' }], symbol: 'circle', symbolSize: 6, lineStyle: { width: 2, color: '#22d3ee' }, areaStyle: { color: 'rgba(34,211,238,0.12)' }, itemStyle: { color: '#22d3ee' } }]
    })
  }
}

function resize() { pieChart?.resize(); radarChart?.resize() }
onMounted(() => { load(); window.addEventListener('resize', resize) })
onUnmounted(() => { window.removeEventListener('resize', resize); pieChart?.dispose(); radarChart?.dispose() })
</script>

<style scoped>
@import './page-shared.css';
.tag-cloud { display: flex; flex-wrap: wrap; gap: 8px; padding: 16px; align-items: center; justify-content: center; height: 100%; min-height: 200px; }
.tag-item { padding: 3px 12px; border-radius: 20px; background: rgba(255,255,255,0.03); border: 1px solid var(--border-subtle); cursor: default; transition: all 0.2s var(--ease-out); animation: breathe 3s ease-in-out infinite; }
.tag-item:hover { transform: scale(1.12); border-color: var(--border-hover); }
@keyframes breathe { 0%,100% { opacity: .7 } 50% { opacity: 1 } }
</style>
