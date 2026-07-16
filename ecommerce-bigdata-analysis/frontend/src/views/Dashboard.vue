<template>
  <div class="dashboard">
    <!-- ====== 页面顶栏 ====== -->
    <header class="page-header">
      <div class="header-left">
        <h1 class="page-title">数据大屏</h1>
        <span class="page-subtitle">电商经营数据总览</span>
      </div>
      <div class="header-center">
        <!-- 全局时间筛选器 -->
        <div class="time-filter">
          <el-radio-group v-model="timeGranularity" size="small" @change="refreshAll">
            <el-radio-button value="day">日</el-radio-button>
            <el-radio-button value="week">周</el-radio-button>
            <el-radio-button value="month">月</el-radio-button>
            <el-radio-button value="quarter">季度</el-radio-button>
          </el-radio-group>
          <el-date-picker
            v-model="timeRange"
            type="datetimerange"
            range-separator="至"
            start-placeholder="开始日期"
            end-placeholder="结束日期"
            size="small"
            class="time-picker"
            @change="refreshAll"
          />
        </div>
      </div>
      <div class="header-right">
        <el-button size="small" @click="refreshAll" :icon="Refresh" :loading="loading">刷新</el-button>
        <span class="update-time">更新：{{ updateTime }}</span>
      </div>
    </header>

    <!-- ====== 加载骨架屏 ====== -->
    <template v-if="loading">
      <div class="skeleton-container">
        <el-skeleton :rows="3" animated />
      </div>
    </template>

    <template v-else>
      <!-- ====== 一、顶部通栏 - 平台全局总览 ====== -->
      <section class="overview-section">
        <h2 class="section-title">平台全局总览</h2>
        <div class="overview-grid">
          <div
            v-for="item in overviewData"
            :key="item.key"
            class="overview-card"
          >
            <div class="card-header">
              <span class="card-title">{{ item.title }}</span>
              <el-tooltip :content="item.description" placement="top" effect="dark">
                <el-icon class="info-icon"><InfoFilled /></el-icon>
              </el-tooltip>
            </div>
            <div class="card-value">
              <span class="value-number">{{ formatNumber(item.value) }}</span>
              <span class="value-unit">{{ item.unit }}</span>
            </div>
            <div class="card-growth">
              <!-- 环比 -->
              <span v-if="item.growth_cw.rate !== null" class="growth-tag" :class="{ up: item.growth_cw.is_up, down: item.growth_cw.is_down }">
                <el-icon v-if="item.growth_cw.is_up"><Top /></el-icon>
                <el-icon v-else-if="item.growth_cw.is_down"><Bottom /></el-icon>
                {{ item.growth_cw.label }}
              </span>
              <span v-else class="growth-placeholder">{{ item.growth_cw.label }}</span>
              <span class="growth-type">环比</span>
              <!-- 同比 -->
              <span v-if="item.growth_yoy.rate !== null" class="growth-tag" :class="{ up: item.growth_yoy.is_up, down: item.growth_yoy.is_down }">
                <el-icon v-if="item.growth_yoy.is_up"><Top /></el-icon>
                <el-icon v-else-if="item.growth_yoy.is_down"><Bottom /></el-icon>
                {{ item.growth_yoy.label }}
              </span>
              <span class="growth-type">同比</span>
            </div>
          </div>
        </div>
      </section>

      <!-- ====== 二、主体三区块 ====== -->
      <div class="main-content">
        <!-- 订单分析 -->
        <section class="block-section">
          <div class="block-header">
            <h3 class="block-title">{{ orderData.block_title }}</h3>
            <div class="block-actions">
              <el-switch v-model="showOrderChart" active-text="图表" size="small" />
            </div>
          </div>
          <div class="block-kpis">
            <div v-for="kpi in orderData.kpis" :key="kpi.key" class="mini-card">
              <div class="mini-card-top">
                <span class="mini-label">{{ kpi.title }}</span>
                <el-tooltip :content="kpi.description" placement="top" effect="dark">
                  <el-icon class="info-icon-sm"><InfoFilled /></el-icon>
                </el-tooltip>
              </div>
              <div class="mini-value">{{ formatNumber(kpi.value) }}<small>{{ kpi.unit }}</small></div>
              <div class="mini-growth">
                <span v-if="kpi.growth_cw.rate !== null" :class="kpi.growth_cw.is_up ? 'up' : 'down'">
                  {{ kpi.growth_cw.label }}
                </span>
                <span v-else class="gray-text">{{ kpi.growth_cw.label }}</span>
              </div>
            </div>
          </div>
          <div v-if="showOrderChart" class="block-chart">
            <div ref="orderChartRef" style="height:260px"></div>
          </div>
        </section>

        <!-- GMV营收分析 -->
        <section class="block-section">
          <div class="block-header">
            <h3 class="block-title">{{ gmvData.block_title }}</h3>
            <div class="block-actions">
              <el-switch v-model="showGmvChart" active-text="图表" size="small" />
            </div>
          </div>
          <div class="block-kpis">
            <div v-for="kpi in gmvData.kpis" :key="kpi.key" class="mini-card">
              <div class="mini-card-top">
                <span class="mini-label">{{ kpi.title }}</span>
                <el-tooltip :content="kpi.description" placement="top" effect="dark">
                  <el-icon class="info-icon-sm"><InfoFilled /></el-icon>
                </el-tooltip>
              </div>
              <div class="mini-value">{{ formatNumber(kpi.value) }}<small>{{ kpi.unit }}</small></div>
              <div class="mini-growth">
                <span v-if="kpi.growth_cw.rate !== null" :class="kpi.growth_cw.is_up ? 'up' : 'down'">
                  {{ kpi.growth_cw.label }}
                </span>
                <span v-else class="gray-text">{{ kpi.growth_cw.label }}</span>
              </div>
            </div>
          </div>
          <div v-if="showGmvChart" class="block-chart" style="display:flex; gap:12px;">
            <div ref="gmvChartRef" style="flex:1;height:260px"></div>
            <div ref="gmvPieRef" style="width:280px;height:260px"></div>
          </div>
        </section>

        <!-- 用户消费分析 -->
        <section class="block-section">
          <div class="block-header">
            <h3 class="block-title">{{ userData.block_title }}</h3>
            <div class="block-actions">
              <el-switch v-model="showUserChart" active-text="图表" size="small" />
            </div>
          </div>
          <div class="block-kpis">
            <div v-for="kpi in userData.kpis" :key="kpi.key" class="mini-card">
              <div class="mini-card-top">
                <span class="mini-label">{{ kpi.title }}</span>
                <el-tooltip :content="kpi.description" placement="top" effect="dark">
                  <el-icon class="info-icon-sm"><InfoFilled /></el-icon>
                </el-tooltip>
              </div>
              <div class="mini-value">{{ formatNumber(kpi.value) }}<small>{{ kpi.unit }}</small></div>
              <div class="mini-growth">
                <span v-if="kpi.growth_cw.rate !== null" :class="kpi.growth_cw.is_up ? 'up' : 'down'">
                  {{ kpi.growth_cw.label }}
                </span>
                <span v-else class="gray-text">{{ kpi.growth_cw.label }}</span>
              </div>
            </div>
          </div>
          <div v-if="showUserChart" class="block-chart">
            <div ref="userChartRef" style="height:260px"></div>
          </div>
        </section>
      </div>
    </template>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted, nextTick, watch } from 'vue'
import { Refresh, InfoFilled, Top, Bottom } from '@element-plus/icons-vue'
import * as echarts from 'echarts'

// ========== 响应式状态 ==========
const loading = ref(true)
const updateTime = ref('')
const timeGranularity = ref('day')
const timeRange = ref(null)
const showOrderChart = ref(true)
const showGmvChart = ref(true)
const showUserChart = ref(true)

const overviewData = ref([])
const orderData = ref({ kpis: [], chart: {} })
const gmvData = ref({ kpis: [], chart: {}, pie_chart: {} })
const userData = ref({ kpis: [], chart: {} })

// ========== 图表引用 ==========
const orderChartRef = ref(null)
const gmvChartRef = ref(null)
const gmvPieRef = ref(null)
const userChartRef = ref(null)

let orderChart = null, gmvChart = null, gmvPie = null, userChart = null

// ========== 格式化 ==========
function formatNumber(val) {
  if (val === null || val === undefined) return '—'
  if (val >= 10000) return (val / 10000).toFixed(1) + '万'
  return val.toLocaleString()
}

// ========== 加载数据 ==========
async function fetchData(url) {
  try {
    const res = await fetch(url)
    return await res.json()
  } catch {
    return null
  }
}

async function loadAllData() {
  loading.value = true
  const [overview, order, gmv, user] = await Promise.all([
    fetchData('/api/dashboard/api/platform-overview/'),
    fetchData('/api/dashboard/api/order-analysis/'),
    fetchData('/api/dashboard/api/gmv-analysis/'),
    fetchData('/api/dashboard/api/user-consumption/'),
  ])
  if (overview) overviewData.value = overview.indicators
  if (order) orderData.value = order
  if (gmv) gmvData.value = gmv
  if (user) userData.value = user
  updateTime.value = new Date().toLocaleString()
  await nextTick()
  initCharts()
  loading.value = false
}

// ========== ECharts 渲染 ==========
function initChart(el, option) {
  if (!el) return null
  const chart = echarts.init(el)
  chart.setOption(option)
  return chart
}

function initCharts() {
  // 订单趋势
  if (orderData.value.chart) {
    const c = orderData.value.chart
    orderChart = initChart(orderChartRef.value, {
      tooltip: { trigger: 'axis' },
      legend: { data: c.series.map(s => s.name), bottom: 0, textStyle: { color: '#94a3b8' } },
      grid: { top: 20, left: 50, right: 20, bottom: 40 },
      xAxis: { type: 'category', data: c.categories, axisLabel: { color: '#94a3b8' } },
      yAxis: { type: 'value', splitLine: { lineStyle: { color: 'rgba(148,163,184,0.1)' } } },
      series: c.series.map((s, i) => ({
        name: s.name, type: 'line', data: s.data, smooth: true,
        lineStyle: { width: 2, color: ['#22d3ee', '#a78bfa'][i] },
        areaStyle: { color: new echarts.graphic.LinearGradient(0,0,0,1, [
          { offset:0, color: ['rgba(34,211,238,0.2)','rgba(167,139,250,0.2)'][i] },
          { offset:1, color: ['rgba(34,211,238,0.01)','rgba(167,139,250,0.01)'][i] },
        ])},
      })),
    })
  }

  // GMV 营收柱状图
  if (gmvData.value.chart) {
    const c = gmvData.value.chart
    gmvChart = initChart(gmvChartRef.value, {
      tooltip: { trigger: 'axis' },
      legend: { data: c.series.map(s => s.name), bottom: 0, textStyle: { color: '#94a3b8' } },
      grid: { top: 20, left: 50, right: 20, bottom: 40 },
      xAxis: { type: 'category', data: c.categories, axisLabel: { color: '#94a3b8' } },
      yAxis: { type: 'value', splitLine: { lineStyle: { color: 'rgba(148,163,184,0.1)' } } },
      series: c.series.map((s, i) => ({
        name: s.name, type: 'bar', data: s.data, barWidth: '30%',
        itemStyle: { borderRadius: [4,4,0,0], color: ['#22d3ee', '#f43f5e'][i] },
      })),
    })

    // GMV 品类饼图
    gmvPie = initChart(gmvPieRef.value, {
      tooltip: { trigger: 'item', formatter: '{b}: {d}%' },
      series: [{
        type: 'pie', radius: ['45%', '70%'],
        center: ['50%', '50%'],
        label: { show: true, formatter: '{b}\n{d}%', color: '#94a3b8', fontSize: 11 },
        data: (gmvData.value.pie_chart?.data || []).map((d, i) => ({
          ...d, itemStyle: {
            color: ['#22d3ee','#a78bfa','#fbbf24','#f43f5e','#34d399'][i],
          },
        })),
      }],
    })
  }

  // 用户消费趋势
  if (userData.value.chart) {
    const c = userData.value.chart
    userChart = initChart(userChartRef.value, {
      tooltip: { trigger: 'axis' },
      legend: { data: c.series.map(s => s.name), bottom: 0, textStyle: { color: '#94a3b8' } },
      grid: { top: 20, left: 50, right: 20, bottom: 40 },
      xAxis: { type: 'category', data: c.categories, axisLabel: { color: '#94a3b8' } },
      yAxis: [
        { type: 'value', name: 'ARPU(¥)', splitLine: { lineStyle: { color: 'rgba(148,163,184,0.1)' } } },
        { type: 'value', name: '转化率(%)', splitLine: { show: false } },
      ],
      series: [
        { name: c.series[0]?.name || 'ARPU', type: 'line', data: c.series[0]?.data || [],
          yAxisIndex: 0, smooth: true, lineStyle: { color: '#22d3ee', width: 2 },
          areaStyle: { color: new echarts.graphic.LinearGradient(0,0,0,1,[
            { offset:0, color: 'rgba(34,211,238,0.2)' }, { offset:1, color: 'rgba(34,211,238,0.01)' },
          ])},
        },
        { name: c.series[1]?.name || '转化率', type: 'line', data: c.series[1]?.data || [],
          yAxisIndex: 1, smooth: true, lineStyle: { color: '#fbbf24', width: 2 },
        },
      ],
    })
  }
}

// ========== 刷新 & 自适应 ==========
function refreshAll() {
  loadAllData()
}

function handleResize() {
  [orderChart, gmvChart, gmvPie, userChart].forEach(c => c?.resize())
}

// ========== 生命周期 ==========
onMounted(() => {
  loadAllData()
  window.addEventListener('resize', handleResize)
})

onUnmounted(() => {
  window.removeEventListener('resize', handleResize)
  ;[orderChart, gmvChart, gmvPie, userChart].forEach(c => c?.dispose())
})
</script>

<style scoped>
.dashboard {
  padding: 20px 24px;
  min-height: 100vh;
  background: #f5f7fa;
}
/* 页面头 */
.page-header {
  display: flex; align-items: center; justify-content: space-between;
  margin-bottom: 20px; flex-wrap: wrap; gap: 12px;
}
.header-left { display: flex; align-items: baseline; gap: 12px; }
.page-title { font-size: 22px; font-weight: 600; color: #1e293b; margin: 0; }
.page-subtitle { font-size: 13px; color: #94a3b8; }
.header-center { display: flex; align-items: center; gap: 12px; }
.time-filter { display: flex; align-items: center; gap: 8px; }
.time-picker { width: 240px; }
.header-right { display: flex; align-items: center; gap: 12px; }
.update-time { font-size: 12px; color: #94a3b8; }

/* 骨架屏 */
.skeleton-container { padding: 40px; background: #fff; border-radius: 12px; }

/* 区块标题 */
.section-title, .block-title {
  font-size: 16px; font-weight: 600; color: #1e293b; margin: 0;
}

/* ===== 顶部通栏4卡片 ===== */
.overview-section {
  background: #fff; border-radius: 10px; padding: 20px; margin-bottom: 20px;
  box-shadow: 0 1px 3px rgba(0,0,0,0.06);
}
.overview-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px; margin-top: 16px; }
.overview-card {
  background: linear-gradient(135deg, #f0f9ff, #eff6ff);
  border-radius: 10px; padding: 18px 20px;
  border: 1px solid #e0f2fe;
}
.overview-card:hover { box-shadow: 0 4px 12px rgba(59,130,246,0.12); }
.card-header { display: flex; align-items: center; gap: 6px; }
.card-title { font-size: 13px; color: #64748b; }
.info-icon { font-size: 14px; color: #94a3b8; cursor: help; }
.card-value { margin: 8px 0 6px; }
.value-number { font-size: 28px; font-weight: 700; color: #1e293b; letter-spacing: -1px; }
.value-unit { font-size: 14px; color: #64748b; margin-left: 4px; }
.card-growth { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.growth-tag {
  display: inline-flex; align-items: center; gap: 2px;
  font-size: 12px; font-weight: 500; padding: 1px 6px; border-radius: 4px;
}
.growth-tag.up { color: #059669; background: #ecfdf5; }
.growth-tag.down { color: #dc2626; background: #fef2f2; }
.growth-placeholder { font-size: 12px; color: #94a3b8; }
.growth-type { font-size: 11px; color: #94a3b8; }

/* ===== 三主体区块 ===== */
.main-content { display: flex; flex-direction: column; gap: 20px; }
.block-section {
  background: #fff; border-radius: 10px; padding: 20px;
  box-shadow: 0 1px 3px rgba(0,0,0,0.06);
}
.block-header { display: flex; align-items: center; justify-content: space-between; margin-bottom: 16px; }
.block-actions { display: flex; align-items: center; gap: 8px; }

/* 指标小卡片组 */
.block-kpis { display: flex; gap: 12px; margin-bottom: 16px; flex-wrap: wrap; }
.mini-card {
  flex: 1; min-width: 140px;
  background: #f8fafc; border-radius: 8px; padding: 14px 16px;
  border: 1px solid #f1f5f9;
}
.mini-card:hover { border-color: #22d3ee; }
.mini-card-top { display: flex; align-items: center; gap: 4px; }
.mini-label { font-size: 12px; color: #94a3b8; }
.info-icon-sm { font-size: 12px; color: #94a3b8; cursor: help; }
.mini-value { font-size: 20px; font-weight: 700; color: #1e293b; margin: 6px 0; }
.mini-value small { font-size: 12px; font-weight: 400; color: #94a3b8; }
.mini-growth { font-size: 12px; }
.mini-growth .up { color: #059669; }
.mini-growth .down { color: #dc2626; }
.gray-text { color: #94a3b8; }

.block-chart { border-top: 1px solid #f1f5f9; padding-top: 12px; }
</style>
