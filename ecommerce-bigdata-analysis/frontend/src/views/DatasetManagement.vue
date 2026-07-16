<template>
  <div class="page-container">
    <div class="page-header">
      <h2 class="page-title">数据集管理</h2>
      <p class="page-desc">管理所有已导入的数据集，查看详情、分析或删除</p>
      <div class="page-actions">
        <el-button type="primary" @click="$router.push('/import')">导入新数据</el-button>
      </div>
    </div>

    <!-- 过滤 -->
    <el-card shadow="never" class="filter-card">
      <el-form :inline="true" size="small">
        <el-form-item label="领域">
          <el-select v-model="domainFilter" clearable placeholder="全部" style="width: 120px">
            <el-option label="电商" value="ecommerce" />
            <el-option label="气候" value="weather" />
            <el-option label="金融" value="finance" />
            <el-option label="教育" value="education" />
            <el-option label="医疗" value="medical" />
            <el-option label="通用" value="general" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button @click="loadDatasets">查询</el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 数据集列表 -->
    <el-table :data="datasets" v-loading="loading" stripe style="width: 100%">
      <el-table-column prop="name" label="数据集名称" min-width="180" show-overflow-tooltip />
      <el-table-column label="领域" width="100">
        <template #default="{ row }">
          <DomainBadge :domain="row.domain" />
        </template>
      </el-table-column>
      <el-table-column prop="file_type" label="格式" width="80" />
      <el-table-column label="数据量" width="120">
        <template #default="{ row }">{{ row.row_count }} 行 × {{ row.column_count }} 列</template>
      </el-table-column>
      <el-table-column label="质量评分" width="110">
        <template #default="{ row }">
          <el-progress
            :percentage="Math.round(row.quality_score)"
            :color="row.quality_score >= 80 ? '#10b981' : row.quality_score >= 60 ? '#f59e0b' : '#f43f5e'"
            :width="80"
            type="circle"
            :stroke-width="6"
            :show-text="false"
          />
          <span class="score-text">{{ Math.round(row.quality_score) }}</span>
        </template>
      </el-table-column>
      <el-table-column label="状态" width="90">
        <template #default="{ row }">
          <el-tag :type="row.status === 'completed' ? 'success' : 'info'" size="small">
            {{ row.status_display }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="创建时间" width="160">
        <template #default="{ row }">{{ formatDate(row.created_at) }}</template>
      </el-table-column>
      <el-table-column label="操作" width="200" fixed="right">
        <template #default="{ row }">
          <el-button type="primary" link size="small" @click="viewDataset(row)">查看</el-button>
          <el-button type="success" link size="small" @click="analyzeDataset(row)">分析</el-button>
          <el-popconfirm title="确认删除？" @confirm="deleteDataset(row)">
            <template #reference>
              <el-button type="danger" link size="small">删除</el-button>
            </template>
          </el-popconfirm>
        </template>
      </el-table-column>
    </el-table>

    <el-empty v-if="!datasets.length && !loading" description="暂无数据集" />

    <!-- 数据集详情对话框 -->
    <el-dialog v-model="detailVisible" :title="detailDataset?.name" width="70%">
      <div v-if="detailDataset">
        <el-descriptions :column="3" border>
          <el-descriptions-item label="领域">
            <DomainBadge :domain="detailDataset.domain" />
          </el-descriptions-item>
          <el-descriptions-item label="格式">{{ detailDataset.file_type }}</el-descriptions-item>
          <el-descriptions-item label="行数">{{ detailDataset.row_count }}</el-descriptions-item>
          <el-descriptions-item label="列数">{{ detailDataset.column_count }}</el-descriptions-item>
          <el-descriptions-item label="质量评分">{{ Math.round(detailDataset.quality_score) }}</el-descriptions-item>
          <el-descriptions-item label="状态">{{ detailDataset.status_display }}</el-descriptions-item>
        </el-descriptions>

        <h4 class="section-title" v-if="detailDataset.field_schema?.length">字段结构</h4>
        <el-table :data="detailDataset.field_schema" border size="small" max-height="300">
          <el-table-column prop="name" label="字段名" />
          <el-table-column prop="type" label="类型" />
          <el-table-column prop="count" label="非空数" />
        </el-table>

        <div class="detail-actions">
          <el-button type="primary" @click="analyzeDataset(detailDataset)">智能分析</el-button>
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted, watch } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import importApi from '@/api/import'
import insightsApi from '@/api/insights'
import DomainBadge from '@/components/DomainBadge.vue'

const router = useRouter()
const datasets = ref([])
const loading = ref(false)
const domainFilter = ref('')
const detailVisible = ref(false)
const detailDataset = ref(null)

function formatDate(d) {
  if (!d) return '-'
  return new Date(d).toLocaleString('zh-CN', { hour12: false })
}

async function loadDatasets() {
  loading.value = true
  try {
    const params = {}
    if (domainFilter.value) params.domain = domainFilter.value
    const res = await importApi.getDatasets(params)
    datasets.value = res.data
  } catch (e) {
    ElMessage.error('加载失败')
  } finally {
    loading.value = false
  }
}

watch(domainFilter, () => loadDatasets())

function viewDataset(row) {
  detailDataset.value = row
  detailVisible.value = true
}

async function analyzeDataset(row) {
  try {
    const res = await insightsApi.generateInsights(row.id)
    if (res.data.report_id) {
      ElMessage.success('分析完成')
      router.push(`/insights/${res.data.report_id}`)
    }
  } catch (e) {
    ElMessage.error('分析失败: ' + (e.response?.data?.error || e.message))
  }
}

async function deleteDataset(row) {
  try {
    await importApi.deleteDataset(row.id)
    ElMessage.success('已删除')
    loadDatasets()
  } catch (e) {
    ElMessage.error('删除失败')
  }
}

onMounted(loadDatasets)
</script>

<style scoped>
.filter-card { margin-bottom: 16px; }
.score-text { margin-left: 8px; font-weight: 600; font-size: 14px; vertical-align: middle; }
.section-title { font-weight: 600; margin: 16px 0 8px; }
.detail-actions { margin-top: 16px; }
</style>
