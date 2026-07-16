<template>
  <div class="page-container">
    <div class="page-header">
      <h2 class="page-title">报告中心</h2>
      <p class="page-desc">所有已生成的智能分析报告</p>
    </div>

    <el-table :data="reports" v-loading="loading" stripe style="width: 100%">
      <el-table-column prop="title" label="报告标题" min-width="200" show-overflow-tooltip />
      <el-table-column label="领域" width="90">
        <template #default="{ row }">
          <DomainBadge :domain="row.domain" />
        </template>
      </el-table-column>
      <el-table-column label="状态" width="90">
        <template #default="{ row }">
          <el-tag :type="row.status === 'completed' ? 'success' : 'info'" size="small">
            {{ row.status_display }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="summary" label="摘要" min-width="240" show-overflow-tooltip />
      <el-table-column label="质量评分" width="100">
        <template #default="{ row }">
          <el-progress
            :percentage="Math.round(row.quality_score)"
            :color="row.quality_score >= 80 ? '#10b981' : row.quality_score >= 60 ? '#f59e0b' : '#f43f5e'"
            :width="60"
            type="circle"
            :stroke-width="6"
            :show-text="false"
          />
          <span class="score-text">{{ Math.round(row.quality_score) }}</span>
        </template>
      </el-table-column>
      <el-table-column label="创建时间" width="160">
        <template #default="{ row }">{{ formatDate(row.created_at) }}</template>
      </el-table-column>
      <el-table-column label="操作" width="120" fixed="right">
        <template #default="{ row }">
          <el-button type="primary" link size="small" @click="viewReport(row)">查看</el-button>
          <el-button type="success" link size="small" @click="exportReport(row)">导出</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-empty v-if="!reports.length && !loading" description="暂无分析报告" />
  </div>
</template>

<script setup>
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import insightsApi from '@/api/insights'
import DomainBadge from '@/components/DomainBadge.vue'
import { usePageData } from '@/composables/usePageData'

const router = useRouter()

const { data: reports, loading, refetch } = usePageData(
  async () => {
    const res = await insightsApi.getHistory()
    return res.data
  },
  { staleTime: 30000, initialValue: [] }
)

function formatDate(d) {
  if (!d) return '-'
  return new Date(d).toLocaleString('zh-CN', { hour12: false })
}

function viewReport(row) {
  router.push(`/insights/${row.id}`)
}

async function exportReport(row) {
  try {
    const res = await insightsApi.exportReport(row.id, 'markdown')
    const blob = new Blob([res.data.content], { type: 'text/plain;charset=utf-8' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = res.data.filename || `报告_${row.id}.md`
    a.click()
    URL.revokeObjectURL(url)
    ElMessage.success('导出成功')
  } catch (e) {
    ElMessage.error('导出失败')
  }
}
</script>

<style scoped>
@import './page-shared.css';
.score-text { margin-left: 8px; font-weight: 600; font-size: 14px; vertical-align: middle; }
</style>
