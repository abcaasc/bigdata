<template>
  <div class="dynamic-dashboard">
    <!-- 顶部导航栏 -->
    <div class="dashboard-topbar">
      <div class="topbar-left">
        <div class="platform-logo">
          <span class="logo-icon">◆</span>
          <span class="logo-text">数据大屏</span>
        </div>
        <div class="dataset-switcher">
          <el-select
            v-model="currentDatasetId"
            placeholder="选择数据集驱动大屏"
            size="large"
            style="width: 320px"
            @change="onDatasetChange"
            filterable
          >
            <el-option
              v-for="ds in datasets"
              :key="ds.id"
              :label="`${ds.name}`"
              :value="ds.id"
            >
              <div class="ds-option">
                <span class="ds-name">{{ ds.name }}</span>
                <el-tag size="small" :type="domainTagType(ds.domain)" effect="plain">
                  {{ ds.domain_display || ds.domain }}
                </el-tag>
              </div>
            </el-option>
          </el-select>
        </div>
      </div>
      <div class="topbar-right">
        <!-- 时间范围选择器 -->
        <el-date-picker
          v-model="dateRange"
          type="daterange"
          range-separator="至"
          start-placeholder="开始日期"
          end-placeholder="结束日期"
          size="small"
          style="width: 200px"
          :shortcuts="dateShortcuts"
          @change="onDateRangeChange"
          unlink-panels
        />
        <!-- 自动刷新开关 -->
        <el-tooltip content="自动刷新(30秒)" placement="top">
          <el-switch
            v-model="autoRefresh"
            active-icon="Refresh"
            inactive-icon="Refresh"
            size="small"
            style="margin-right:8px"
          />
        </el-tooltip>
        <!-- 最后更新时间 -->
        <span v-if="lastUpdated" class="last-updated">
          <el-icon style="vertical-align:-2px"><Timer /></el-icon> {{ lastUpdated }}
        </span>
        <el-dropdown @command="handleExport" v-if="currentDatasetId" trigger="click">
          <el-button type="primary" size="default">
            <el-icon><Download /></el-icon> 导出
            <el-icon class="el-icon--right"><ArrowDown /></el-icon>
          </el-button>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item divided command="report-pdf">
                <el-icon><Document /></el-icon> 导出分析报告 (PDF)
              </el-dropdown-item>
              <el-dropdown-item command="report-word">
                <el-icon><DocumentCopy /></el-icon> 导出分析报告 (Word)
              </el-dropdown-item>
              <el-dropdown-item command="report-markdown">
                <el-icon><EditPen /></el-icon> 导出分析报告 (Markdown)
              </el-dropdown-item>
              <el-dropdown-item divided command="data-xlsx">
                <el-icon><Grid /></el-icon> 导出数据报表 (Excel 多Sheet)
              </el-dropdown-item>
              <el-dropdown-item command="data-csv">
                <el-icon><List /></el-icon> 导出数据报表 (CSV)
              </el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
        <el-button text @click="fullscreen" :icon="FullScreen" title="全屏" />
        <el-button text @click="refreshDashboard" :icon="Refresh" title="刷新" :loading="loading" />
      </div>
    </div>

    <!-- 未选择数据集 -->
    <el-empty v-if="!currentDatasetId" description="请选择一个数据集查看动态大屏" />

    <!-- 12 列动态网格布局 -->
    <div v-loading="loading" v-if="currentDatasetId && charts.length" class="dashboard-grid">
      <template v-for="chart in sortedConfig" :key="chart.id">
        <!-- KPI 卡片 (通栏) -->
        <div
          v-if="chart.chart_type === 'kpi_cards'"
          class="dashboard-item grid-col-12"
        >
          <KpiCards :data="getChartData(chart)" />
        </div>

        <!-- 数据表格 (通栏) -->
        <div
          v-else-if="chart.chart_type === 'table'"
          class="dashboard-item grid-col-12"
        >
          <DataTable :title="chart.title" :data="getChartData(chart)" />
        </div>

        <!-- ECharts 图表 (按 size 占用列数) -->
        <div
          v-else
          class="dashboard-item"
          :class="columnClass(chart)"
        >
          <ChartWrapper
            :config="chart"
            :data="getChartData(chart)"
          />
        </div>
      </template>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, watch } from 'vue'
import { useRouter } from 'vue-router'
import {
  Download, ArrowDown, FullScreen, Refresh, Timer,
  Document, DocumentCopy, EditPen, Grid, List
} from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import importApi from '@/api/import'
import dashboardApi from '@/api/dashboard'
import exportApi from '@/api/export'
import ChartWrapper from '@/components/charts/ChartWrapper.vue'
import KpiCards from '@/components/charts/KpiCards.vue'
import DataTable from '@/components/charts/DataTable.vue'

const router = useRouter()
const datasets = ref([])
const currentDatasetId = ref(null)
const charts = ref([])
const loading = ref(false)
const autoRefresh = ref(false)       // 自动刷新开关
const lastUpdated = ref('')          // 最后更新时间
const dateRange = ref([])            // 时间范围
const dateShortcuts = [
  { text: '今天', value: () => { const e = new Date(); return [e, e] } },
  { text: '昨天', value: () => { const e = new Date(); const s = new Date(e); s.setDate(s.getDate()-1); return [s, e] } },
  { text: '近7天', value: () => { const e = new Date(); const s = new Date(e); s.setDate(s.getDate()-6); return [s, e] } },
  { text: '近30天', value: () => { const e = new Date(); const s = new Date(e); s.setMonth(s.getMonth()-1); return [s, e] } },
  { text: '本月', value: () => { const e = new Date(); const s = new Date(e.getFullYear(), e.getMonth(), 1); return [s, e] } },
]
let autoRefreshTimer = null          // 定时器句柄

// 自动刷新：每 30 秒重新加载
watch(autoRefresh, (val) => {
  if (val) {
    autoRefreshTimer = setInterval(() => loadDashboard(true), 30000)
  } else {
    if (autoRefreshTimer) { clearInterval(autoRefreshTimer); autoRefreshTimer = null }
  }
})

function formatTime(d) {
  return d.toLocaleString('zh-CN', { hour12: false })
}

// 获取图表数据（响应式字段，通过 getChartData 函数拿到）
function getChartData(chart) {
  return chart._data
}

// 按 position 排序
const sortedConfig = computed(() => {
  return [...charts.value].sort((a, b) => (a.position || 0) - (b.position || 0))
})

const domainColors = { ecommerce: 'success', weather: 'warning', finance: 'danger', education: 'primary', medical: 'info', general: '' }
function domainTagType(d) { return domainColors[d] || '' }

// 12列网格：large=6列, medium=3列, full=12列
function columnClass(chart) {
  const size = chart.size || 'medium'
  const map = { large: 'grid-col-6', medium: 'grid-col-3', full: 'grid-col-12', small: 'grid-col-2' }
  return map[size] || 'grid-col-3'
}

onMounted(async () => {
  try {
    const res = await importApi.getDatasets()
    datasets.value = res.data.filter(d => d.status === 'completed')
    if (datasets.value.length > 0) {
      currentDatasetId.value = datasets.value[0].id
      await loadDashboard()
    }
  } catch (e) {
    ElMessage.error('加载数据集列表失败')
  }
})

async function onDatasetChange(id) {
  if (id) await loadDashboard()
}

function onDateRangeChange(range) {
  if (range) {
    const [s, e] = range
    console.log(`[Dashboard] 时间范围: ${s.toISOString().slice(0,10)} ~ ${e.toISOString().slice(0,10)}`)
  }
}

async function loadDashboard(silent = false) {
  if (!currentDatasetId.value) {
    console.warn('[Dashboard] 没有选中 datasetId，跳过加载')
    return
  }
  const loadId = Date.now()
  window._dashboardLoadId = loadId
  console.group(`[Dashboard #${loadId}] 开始加载数据集 ${currentDatasetId.value}`)
  if (!silent) loading.value = true
  charts.value = []
  try {
    console.log(`[Dashboard #${loadId}] 请求大屏配置...`)
    const res = await dashboardApi.getConfig(currentDatasetId.value)
    // 检查是否已被新加载取代
    if (window._dashboardLoadId !== loadId) { console.log(`[Dashboard #${loadId}] 已被新加载取代，跳过`); console.groupEnd(); return }

    const rawConfig = res.data.config || []
    console.log(`[Dashboard #${loadId}] 配置加载成功，共 ${rawConfig.length} 个图表`)

    // 给每个 chart 添加 _data 字段
    charts.value = rawConfig.map(c => ({ ...c, _data: null }))
    console.log(`[Dashboard #${loadId}] charts.value 已设置`)

    const promises = charts.value.map(async (chart, index) => {
      console.log(`[Dashboard #${loadId}]  ⏳ 图表 [${index}] id=${chart.id}`)
      try {
        const startTime = performance.now()
        const dataRes = await dashboardApi.getChartData(currentDatasetId.value, chart.id)
        if (window._dashboardLoadId !== loadId) { console.log(`[Dashboard #${loadId}] 图表 [${index}] 响应过时，丢弃`); return }
        const elapsed = ((performance.now() - startTime) / 1000).toFixed(2)
        console.log(`[Dashboard #${loadId}]  ✅ 图表 [${index}] id=${chart.id}, ${elapsed}s`)
        // 直接修改 chart 对象（与 charts.value[index] 同一个引用）
        chart._data = dataRes.data
      } catch (err) {
        console.warn(`[Dashboard #${loadId}]  ❌ 图表 [${index}] id=${chart.id} 失败: ${err.message}`)
        if (chart) chart._data = {}
      }
    })
    await Promise.all(promises)
    if (window._dashboardLoadId === loadId) {
      console.log(`[Dashboard #${loadId}] ✅ 全部加载完毕`)
    }
  } catch (e) {
    console.error(`[Dashboard #${loadId}] ❌ 配置加载失败:`, e.message)
    ElMessage.error('加载大屏配置失败')
  } finally {
    if (window._dashboardLoadId === loadId) {
      if (!silent) loading.value = false
      lastUpdated.value = formatTime(new Date())
      console.log(`[Dashboard #${loadId}] loading 已设为 false`)
    }
    console.groupEnd()
  }
}

async function refreshDashboard() {
  await loadDashboard()
  ElMessage.success('大屏已刷新')
}

async function handleExport(cmd) {
  if (!currentDatasetId.value) return
  try {
    if (cmd === 'report-pdf') {
      window.print()
      ElMessage.success('PDF 导出完成（使用浏览器打印）')
    } else if (cmd === 'report-word') {
      const res = await exportApi.exportReport(currentDatasetId.value, 'word')
      downloadBlob(new Blob([res.data.content], { type: 'application/msword' }), res.data.filename || '报告.doc')
      ElMessage.success('Word 导出成功')
    } else if (cmd === 'report-markdown') {
      const res = await exportApi.exportReport(currentDatasetId.value, 'markdown')
      downloadBlob(new Blob([res.data.content], { type: 'text/markdown;charset=utf-8' }), res.data.filename || '报告.md')
      ElMessage.success('Markdown 导出成功')
    } else if (cmd === 'data-xlsx') {
      const res = await exportApi.exportData(currentDatasetId.value, 'xlsx')
      const content = JSON.stringify(res.data.sheets, null, 2)
      downloadBlob(new Blob([content], { type: 'application/json;charset=utf-8' }), `${res.data.filename || '数据报表'}.json`)
      ElMessage.success('Excel 数据已导出')
    } else if (cmd === 'data-csv') {
      const res = await exportApi.exportData(currentDatasetId.value, 'csv')
      if (res.data.content) {
        downloadBlob(new Blob(['\ufeff' + res.data.content], { type: 'text/csv;charset=utf-8' }), res.data.filename || '数据报表.csv')
      }
      ElMessage.success('CSV 导出成功')
    }
  } catch (e) {
    ElMessage.error('导出失败')
  }
}

function downloadBlob(blob, filename) {
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url; a.download = filename; a.click()
  URL.revokeObjectURL(url)
}

onUnmounted(() => {
  if (autoRefreshTimer) { clearInterval(autoRefreshTimer); autoRefreshTimer = null }
})

function fullscreen() {
  if (!document.fullscreenElement) {
    document.documentElement.requestFullscreen()
  } else {
    document.exitFullscreen()
  }
}
</script>

<style scoped>
.dynamic-dashboard {
  padding: 16px 0 32px;
  animation: pageFadeIn 0.3s ease;
}
@keyframes pageFadeIn { from { opacity: 0.3; } to { opacity: 1; } }

/* 顶部栏 */
.dashboard-topbar {
  display: flex; justify-content: space-between; align-items: center;
  margin-bottom: 20px; flex-wrap: wrap; gap: 12px;
}
.topbar-left { display: flex; align-items: center; gap: 20px; }

.platform-logo { display: flex; align-items: center; gap: 8px; }
.logo-icon { font-size: 24px; color: #06b6d4; }
.logo-text { font-size: 20px; font-weight: 700; color: var(--text-primary, #1f2937); }

.topbar-right { display: flex; align-items: center; gap: 8px; }
.last-updated { font-size: 12px; color: var(--text-tertiary, #9ca3af); margin-right: 4px; white-space: nowrap; }

.ds-option { display: flex; align-items: center; justify-content: space-between; width: 100%; }
.ds-name { flex: 1; overflow: hidden; text-overflow: ellipsis; }

/* 12 列网格系统 */
.dashboard-grid {
  display: grid;
  grid-template-columns: repeat(12, 1fr);
  gap: 16px;
}
.dashboard-item {
  background: var(--bg-card, #fff);
  border-radius: 12px;
  padding: 16px;
  border: 1px solid var(--border-color, #e5e7eb);
  transition: box-shadow 0.2s, transform 0.2s;
  min-height: 200px;
}
.dashboard-item:hover {
  box-shadow: 0 4px 20px rgba(0,0,0,0.06);
  transform: translateY(-1px);
}

.grid-col-2 { grid-column: span 2; }
.grid-col-3 { grid-column: span 3; }
.grid-col-4 { grid-column: span 4; }
.grid-col-6 { grid-column: span 6; }
.grid-col-8 { grid-column: span 8; }
.grid-col-12 { grid-column: 1 / -1; }

/* 响应式：≤1200px 切为 8 列 */
@media (max-width: 1200px) {
  .dashboard-grid { grid-template-columns: repeat(8, 1fr); }
  .grid-col-6 { grid-column: span 4; }
  .grid-col-3 { grid-column: span 4; }
  .grid-col-4 { grid-column: span 4; }
}
/* ≤768px 切为 4 列 */
@media (max-width: 768px) {
  .dashboard-grid { grid-template-columns: repeat(4, 1fr); }
  .grid-col-6, .grid-col-3, .grid-col-4, .grid-col-8 { grid-column: span 4; }
}
</style>
