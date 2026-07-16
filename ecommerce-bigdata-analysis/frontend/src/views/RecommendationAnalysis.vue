<template>
  <div class="rec-page">
    <!-- 页面标题 -->
    <div class="page-header">
      <h2>智能推荐分析</h2>
      <p class="page-desc">
        基于 FP-Growth 关联规则挖掘与 Holt-Winters 时序预测模型，提供商品关联推荐与爆款潜力预测
      </p>
      <div class="header-actions" v-if="datasets.length">
        <span class="filter-label">选择数据集：</span>
        <el-select v-model="selectedDatasetId" placeholder="请选择数据集" style="width: 280px" @change="onDatasetChange">
          <el-option
            v-for="ds in datasets"
            :key="ds.id"
            :label="`${ds.name} (${ds.row_count?.toLocaleString() || 0}行)`"
            :value="ds.id"
            :disabled="ds.status !== 'completed'"
          />
        </el-select>
      </div>
    </div>

    <el-empty v-if="!datasets.length && !loading" description="暂无已上传的数据集" />

    <!-- 主内容：两个 Tab -->
    <div v-else-if="selectedDatasetId" class="rec-content">
      <el-tabs v-model="activeTab" type="border-card">
        <!-- Tab 1: 关联规则 -->
        <el-tab-pane label="🛒 商品关联推荐" name="rules">
          <AssociationRulesPanel :dataset-id="selectedDatasetId" />
        </el-tab-pane>

        <!-- Tab 2: 爆款预测 -->
        <el-tab-pane label="🔥 单品爆款预测" name="hot">
          <HotPredictionPanel :dataset-id="selectedDatasetId" />
        </el-tab-pane>
      </el-tabs>
    </div>

    <el-empty v-else description="请先选择一个数据集" />
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import importApi from '@/api/import'
import AssociationRulesPanel from '@/views/rec/AssociationRulesPanel.vue'
import HotPredictionPanel from '@/views/rec/HotPredictionPanel.vue'

const datasets = ref([])
const loading = ref(false)
const selectedDatasetId = ref(null)
const activeTab = ref('rules')

onMounted(async () => {
  loading.value = true
  try {
    const res = await importApi.getDatasets()
    datasets.value = (Array.isArray(res.data) ? res.data : res.data.results || [])
      .filter(d => d.status === 'completed' || d.status === '已完成')
  } catch {
    datasets.value = []
  }
  loading.value = false
})

function onDatasetChange(id) {
  selectedDatasetId.value = id
}
</script>

<style scoped>
.rec-page {
  padding: 24px;
  max-width: 1400px;
  margin: 0 auto;
}
.page-header {
  margin-bottom: 20px;
}
.page-header h2 {
  margin: 0 0 4px;
  font-size: 22px;
  color: #0f172a;
}
.page-desc {
  color: #64748b;
  font-size: 13px;
  margin: 0 0 12px;
}
.header-actions {
  display: flex;
  align-items: center;
  gap: 8px;
}
.filter-label {
  color: #475569;
  font-size: 13px;
  white-space: nowrap;
}
.rec-content {
  min-height: 400px;
}
</style>
