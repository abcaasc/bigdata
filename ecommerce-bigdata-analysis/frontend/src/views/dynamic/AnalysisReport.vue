<template>
  <!--
    分析报告页 — AnalysisReport
    展示数据集的完整分析结果，包括：
    - 数据摘要（行数、列数、质量评分等）
    - 核心发现（3-5条含精确数值的关键洞察）
    - 异常检测结果
    - 趋势判断
    - 分层级决策建议
  -->
  <div class="page-layout">
    <!-- 页面标题 -->
    <div class="pg-header">
      <div>
        <h2 class="pg-title">分析报告</h2>
        <p class="pg-desc" v-if="report">{{ report.title || '数据智能分析报告' }}</p>
      </div>
      <!-- 操作按钮 -->
      <div class="report-actions" v-if="report">
        <el-button :icon="Download" @click="handleExport('markdown')">导出 Markdown</el-button>
        <el-button :icon="Download" @click="handleExport('html')">导出 HTML</el-button>
        <el-button :icon="Refresh" @click="refreshReport">重新分析</el-button>
      </div>
    </div>

    <!-- 加载状态 -->
    <div v-loading="loading" class="report-content">
      <el-empty v-if="!report && !loading" description="暂无报告数据，请先生成报告" />

      <template v-if="report">
        <!-- ====== 1. 数据摘要 ====== -->
        <section class="report-section fade-in">
          <h3 class="section-title">
            <el-icon><DataAnalysis /></el-icon> 数据摘要
          </h3>
          <el-card shadow="never" class="summary-card">
            <el-descriptions :column="4" border size="small">
              <el-descriptions-item label="数据集名称">{{ report.dataset_name || report.title || '-' }}</el-descriptions-item>
              <el-descriptions-item label="数据行数">{{ report.row_count?.toLocaleString() || '-' }}</el-descriptions-item>
              <el-descriptions-item label="数据列数">{{ report.column_count || '-' }}</el-descriptions-item>
              <el-descriptions-item label="质量评分">
                <el-progress
                  :percentage="Math.round(report.quality_score || 0)"
                  :color="qualityColor(report.quality_score)"
                  :width="60"
                  type="circle"
                  :stroke-width="6"
                  :show-text="false"
                />
                <span class="score-text">{{ Math.round(report.quality_score || 0) }}</span>
              </el-descriptions-item>
            </el-descriptions>
          </el-card>
        </section>

        <!-- ====== 2. 核心发现（3-5条） ====== -->
        <section class="report-section fade-in" v-if="report.findings?.length">
          <h3 class="section-title">
            <el-icon><Search /></el-icon> 核心发现
          </h3>
          <el-row :gutter="16">
            <el-col
              v-for="(finding, i) in report.findings"
              :key="i"
              :xs="24"
              :md="12"
              :lg="8"
              class="finding-col"
            >
              <el-card shadow="never" class="finding-card">
                <div class="finding-icon" :style="{ color: findingColor(i) }">
                  <el-icon :size="22">
                    <component :is="findingIcon(i)" />
                  </el-icon>
                </div>
                <div class="finding-body">
                  <div class="finding-title">{{ finding.title }}</div>
                  <div class="finding-desc">{{ finding.description }}</div>
                  <div class="finding-metric" v-if="finding.metric">
                    <span class="metric-value">{{ finding.metric.value }}</span>
                    <span class="metric-label">{{ finding.metric.label }}</span>
                  </div>
                </div>
              </el-card>
            </el-col>
          </el-row>
        </section>

        <!-- ====== 3. 异常检测结果 ====== -->
        <section class="report-section fade-in" v-if="report.anomalies?.length">
          <h3 class="section-title">
            <el-icon><WarningFilled /></el-icon> 异常检测
          </h3>
          <el-card shadow="never">
            <el-table :data="report.anomalies" border size="small">
              <el-table-column prop="field" label="字段名" min-width="140" />
              <el-table-column prop="type" label="异常类型" width="120">
                <template #default="{ row }">
                  <el-tag :type="row.type === 'outlier' ? 'danger' : 'warning'" size="small">
                    {{ row.type === 'outlier' ? '离群值' : row.type === 'missing' ? '缺失值' : row.type }}
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column prop="count" label="异常数量" width="100" />
              <el-table-column prop="ratio" label="占比" width="90">
                <template #default="{ row }">
                  {{ (row.ratio * 100).toFixed(1) }}%
                </template>
              </el-table-column>
              <el-table-column prop="description" label="说明" min-width="200" show-overflow-tooltip />
              <el-table-column prop="suggestion" label="处理建议" min-width="180" show-overflow-tooltip />
            </el-table>
          </el-card>
        </section>

        <!-- ====== 4. 趋势判断 ====== -->
        <section class="report-section fade-in" v-if="report.trends?.length">
          <h3 class="section-title">
            <el-icon><TrendCharts /></el-icon> 趋势判断
          </h3>
          <el-row :gutter="16">
            <el-col v-for="(trend, i) in report.trends" :key="i" :xs="24" :md="12" :lg="8" class="trend-col">
              <el-card shadow="never" class="trend-card">
                <div class="trend-header">
                  <span class="trend-field">{{ trend.field }}</span>
                  <el-tag
                    :type="trend.direction === 'up' ? 'danger' : trend.direction === 'down' ? 'success' : 'info'"
                    size="small"
                  >
                    {{ trend.direction === 'up' ? '上升' : trend.direction === 'down' ? '下降' : '平稳' }}
                  </el-tag>
                </div>
                <div class="trend-change" :class="trend.direction">
                  {{ trend.direction === 'up' ? '+' : '' }}{{ (trend.change_percent * 100).toFixed(1) }}%
                </div>
                <div class="trend-desc">{{ trend.description }}</div>
              </el-card>
            </el-col>
          </el-row>
        </section>

        <!-- ====== 5. 分层级决策建议 ====== -->
        <section class="report-section fade-in" v-if="report.recommendations?.length">
          <h3 class="section-title">
            <el-icon><List /></el-icon> 决策建议
          </h3>
          <div v-for="(rec, i) in groupedRecommendations" :key="i" class="rec-group">
            <h4 class="rec-level">
              <el-tag :type="levelTag(rec.level)" size="large" class="level-tag">
                {{ levelLabel(rec.level) }}
              </el-tag>
            </h4>
            <el-card shadow="never" class="rec-card">
              <ul class="rec-list">
                <li v-for="(item, j) in rec.items" :key="j" class="rec-item">
                  <el-icon :size="16" class="rec-bullet"><CircleCheck /></el-icon>
                  <span>{{ item.text }}</span>
                  <span v-if="item.expected_impact" class="rec-impact">
                    预期影响: {{ item.expected_impact }}
                  </span>
                </li>
              </ul>
            </el-card>
          </div>
        </section>

        <!-- ====== 完整报告 Markdown ====== -->
        <section class="report-section fade-in" v-if="report.report_markdown">
          <h3 class="section-title">
            <el-icon><Document /></el-icon> 完整报告
          </h3>
          <el-card shadow="never">
            <div class="markdown-body" v-html="renderedMarkdown"></div>
          </el-card>
        </section>
      </template>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  DataAnalysis, Search, WarningFilled, TrendCharts,
  List, Document, Download, Refresh,
  CircleCheck, CircleCloseFilled,
} from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import dynamicApi from '@/api/dynamic'
import insightsApi from '@/api/insights'

const route = useRoute()
const router = useRouter()

const report = ref(null)
const loading = ref(true)

/**
 * 加载报告数据
 * 优先从路由参数获取 reportId，否则使用 datasetId
 */
async function loadReport() {
  loading.value = true
  try {
    // 优先使用 reportId
    const reportId = route.params.reportId
    // 也支持 datasetId 参数
    const datasetId = route.params.datasetId

    if (reportId) {
      const res = await insightsApi.getReport(reportId)
      report.value = res.data
    } else if (datasetId) {
      const res = await dynamicApi.getReport(datasetId)
      report.value = res.data
    } else {
      report.value = null
    }
  } catch (e) {
    ElMessage.error('加载报告失败')
    report.value = null
  } finally {
    loading.value = false
  }
}

/** 质量评分颜色 */
function qualityColor(score) {
  if (!score) return '#94a3b8'
  if (score >= 80) return '#10b981'
  if (score >= 60) return '#f59e0b'
  return '#f43f5e'
}

/** 发现图标循环 */
function findingIcon(index) {
  const icons = ['CircleCheck', 'Search', 'TrendCharts', 'WarningFilled', 'DataAnalysis']
  return icons[index % icons.length]
}

/** 发现卡片颜色 */
function findingColor(index) {
  const colors = ['#10b981', '#3b82f6', '#f59e0b', '#f43f5e', '#8b5cf6']
  return colors[index % colors.length]
}

/** 建议层级标签类型 */
function levelTag(level) {
  const map = { urgent: 'danger', important: 'warning', normal: 'info' }
  return map[level] || 'info'
}

/** 建议层级中文标签 */
function levelLabel(level) {
  const map = { urgent: '紧急', important: '重要', normal: '常规' }
  return map[level] || level
}

/** 按层级分组建议 */
const groupedRecommendations = computed(() => {
  if (!report.value?.recommendations) return []
  const groups = {}
  report.value.recommendations.forEach(r => {
    const level = r.level || 'normal'
    if (!groups[level]) groups[level] = { level, items: [] }
    groups[level].items.push(r)
  })
  const order = { urgent: 0, important: 1, normal: 2 }
  return Object.values(groups).sort((a, b) => (order[a.level] ?? 99) - (order[b.level] ?? 99))
})

/** Markdown 简单渲染 */
const renderedMarkdown = computed(() => {
  if (!report.value?.report_markdown) return ''
  return report.value.report_markdown
    .replace(/\n/g, '<br>')
    .replace(/(#{1,6})\s(.+)/g, '<h$1>$2</h$1>')
    .replace(/- (.+)/g, '<li>$1</li>')
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
})

/** 导出报告 */
async function handleExport(format) {
  const id = route.params.reportId || report.value?.id
  if (!id) return
  try {
    const res = await insightsApi.exportReport(id, format)
    const content = res.data.content
    const blob = new Blob([content], { type: 'text/plain;charset=utf-8' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = res.data.filename || `报告.${format}`
    a.click()
    URL.revokeObjectURL(url)
    ElMessage.success('导出成功')
  } catch (e) {
    ElMessage.error('导出失败')
  }
}

/** 重新分析 */
async function refreshReport() {
  const datasetId = report.value?.dataset || route.params.datasetId
  if (!datasetId) return
  try {
    const res = await insightsApi.generateInsights(datasetId)
    if (res.data.report_id) {
      ElMessage.success('重新分析完成')
      // 重新加载报告
      report.value = null
      const newId = res.data.report_id
      router.replace(`/insights/${newId}`)
      await loadReport()
    }
  } catch (e) {
    ElMessage.error('分析失败')
  }
}

onMounted(loadReport)
</script>

<style scoped>
.report-actions { display: flex; gap: 8px; }
.report-content { min-height: 400px; }

.report-section { margin-bottom: 28px; }

.section-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 600;
  margin-bottom: 14px;
  color: var(--text-primary);
  font-size: var(--font-size-lg);
}

.score-text { margin-left: 6px; font-weight: 600; vertical-align: middle; }

/* 发现卡片 */
.finding-card {
  display: flex;
  gap: 14px;
  margin-bottom: 12px;
  transition: transform 0.2s ease;
}
.finding-card:hover { transform: translateY(-2px); }
.finding-icon { flex-shrink: 0; margin-top: 2px; }
.finding-body { flex: 1; }
.finding-title { font-weight: 600; margin-bottom: 4px; color: var(--text-primary); }
.finding-desc { font-size: 13px; color: var(--text-tertiary); line-height: 1.5; }
.finding-metric { margin-top: 8px; display: flex; align-items: baseline; gap: 6px; }
.metric-value { font-size: 20px; font-weight: 700; color: var(--cyan-500); }
.metric-label { font-size: 12px; color: var(--text-muted); }

/* 趋势卡片 */
.trend-card { margin-bottom: 12px; }
.trend-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px; }
.trend-field { font-weight: 600; }
.trend-change { font-size: 24px; font-weight: 700; margin-bottom: 4px; }
.trend-change.up { color: var(--rose-500); }
.trend-change.down { color: var(--emerald-500); }
.trend-desc { font-size: 13px; color: var(--text-tertiary); }

/* 决策建议分组 */
.rec-group { margin-bottom: 16px; }
.rec-level { margin-bottom: 8px; }
.level-tag { font-size: 14px; padding: 4px 16px; }
.rec-list { list-style: none; padding: 0; margin: 0; }
.rec-item {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  padding: 10px 0;
  border-bottom: 1px solid var(--border-subtle);
  font-size: 14px;
  color: var(--text-primary);
}
.rec-item:last-child { border-bottom: none; }
.rec-bullet { flex-shrink: 0; margin-top: 2px; color: var(--cyan-500); }
.rec-impact {
  margin-left: auto;
  font-size: 12px;
  color: var(--text-muted);
  white-space: nowrap;
  flex-shrink: 0;
}

/* Markdown */
.markdown-body {
  font-size: 14px;
  line-height: 1.8;
  color: var(--text-primary);
  max-height: 600px;
  overflow-y: auto;
}
.markdown-body :deep(h1) { font-size: 20px; margin: 16px 0 8px; }
.markdown-body :deep(h2) { font-size: 18px; margin: 14px 0 6px; }
.markdown-body :deep(h3) { font-size: 16px; margin: 12px 0 4px; }
.markdown-body :deep(li) { margin-left: 20px; }
.markdown-body :deep(strong) { color: var(--cyan-500); }

.fade-in { animation: fadeIn 0.3s ease; }
@keyframes fadeIn { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: translateY(0); } }
</style>
