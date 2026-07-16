<template>
  <div class="page-container">
    <div class="page-header">
      <h2 class="page-title">智能分析报告</h2>
      <p class="page-desc" v-if="report">{{ report.title }}</p>
    </div>

    <div v-loading="loading" class="report-content">
      <!-- 报告未加载 -->
      <el-empty v-if="!report && !loading" description="报告未找到" />

      <!-- 报告头部 -->
      <div v-if="report" class="report-section fade-in">
        <el-card shadow="never">
          <div class="report-meta">
            <DomainBadge :domain="report.domain" />
            <el-tag :type="report.status === 'completed' ? 'success' : 'warning'" size="small">
              {{ report.status_display }}
            </el-tag>
            <span class="meta-date">创建于 {{ formatDate(report.created_at) }}</span>
          </div>
          <QualityGauge v-if="report.quality_score" :score="report.quality_score" :info="{ rows: report.dataset?.row_count, columns: report.dataset?.column_count }" />
        </el-card>
      </div>

      <!-- 核心发现 -->
      <div v-if="report?.findings?.length" class="report-section fade-in">
        <h3 class="section-title"><el-icon><DataAnalysis /></el-icon> 核心发现</h3>
        <el-row :gutter="16">
          <el-col v-for="(f, i) in report.findings" :key="i" :xs="24" :md="12" :lg="8" class="finding-col">
            <InsightCard v-bind="f" />
          </el-col>
        </el-row>
      </div>

      <!-- 决策建议 -->
      <div v-if="report?.recommendations?.length" class="report-section fade-in">
        <h3 class="section-title"><el-icon><List /></el-icon> 决策建议</h3>
        <RecommendationList :recommendations="report.recommendations" />
      </div>

      <!-- 完整报告 Markdown -->
      <div v-if="report?.report_markdown" class="report-section fade-in">
        <h3 class="section-title"><el-icon><Document /></el-icon> 完整报告</h3>
        <el-card shadow="never">
          <div class="markdown-content" v-html="renderedMarkdown"></div>
        </el-card>
      </div>

      <!-- 操作 -->
      <div v-if="report" class="report-actions">
        <el-button type="primary" :icon="Download" @click="exportReport('markdown')">导出 Markdown</el-button>
        <el-button :icon="Download" @click="exportReport('html')">导出 HTML</el-button>
        <el-button :icon="Refresh" @click="refreshAnalysis">重新分析</el-button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { DataAnalysis, List, Document, Download, Refresh } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import insightsApi from '@/api/insights'
import DomainBadge from '@/components/DomainBadge.vue'
import QualityGauge from '@/components/QualityGauge.vue'
import InsightCard from '@/components/InsightCard.vue'
import RecommendationList from '@/components/RecommendationList.vue'
import { usePageData } from '@/composables/usePageData'

const route = useRoute()

const { data: report, loading, refetch } = usePageData(
  async ({ route: r }) => {
    const id = r.params.reportId
    if (!id) return null
    const res = await insightsApi.getReport(id)
    return res.data
  },
  { staleTime: 60000 }
)

function formatDate(d) {
  if (!d) return '-'
  return new Date(d).toLocaleString('zh-CN', { hour12: false })
}

const renderedMarkdown = computed(() => {
  if (!report.value?.report_markdown) return ''
  return report.value.report_markdown
    .replace(/\n/g, '<br>')
    .replace(/(#{1,6})\s(.+)/g, '<h$1>$2</h$1>')
    .replace(/- (.+)/g, '<li>$1</li>')
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
})

async function exportReport(format) {
  try {
    const res = await insightsApi.exportReport(report.value.id, format)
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

async function refreshAnalysis() {
  try {
    const res = await insightsApi.generateInsights(report.value.dataset)
    if (res.data.report_id) {
      ElMessage.success('重新分析完成')
      refetch()
    }
  } catch (e) {
    ElMessage.error('分析失败')
  }
}
</script>

<style scoped>
.report-section { margin-bottom: 24px; }
.report-meta { display: flex; align-items: center; gap: 12px; margin-bottom: 16px; flex-wrap: wrap; }
.meta-date { color: var(--text-secondary, #6b7280); font-size: 13px; }
.section-title { display: flex; align-items: center; gap: 8px; font-weight: 600; margin-bottom: 16px; color: var(--text-primary, #1f2937); font-size: 16px; }
.finding-col { margin-bottom: 12px; }
.markdown-content { font-size: 14px; line-height: 1.8; color: var(--text-primary, #1f2937); max-height: 600px; overflow-y: auto; }
.markdown-content :deep(h1) { font-size: 20px; margin: 16px 0 8px; }
.markdown-content :deep(h2) { font-size: 18px; margin: 14px 0 6px; }
.markdown-content :deep(h3) { font-size: 16px; margin: 12px 0 4px; }
.markdown-content :deep(li) { margin-left: 20px; }
.markdown-content :deep(strong) { color: var(--color-primary, #22d3ee); }
.report-actions { display: flex; gap: 12px; justify-content: center; padding: 24px 0; }
.fade-in { animation: fadeIn 0.3s ease; }
@keyframes fadeIn { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: translateY(0); } }
</style>
