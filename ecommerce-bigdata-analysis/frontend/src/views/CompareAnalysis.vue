<template>
  <div class="page-container">
    <div class="page-header">
      <h2 class="page-title">对比分析</h2>
      <p class="page-desc">选择 2-4 个数据集进行多维度交叉对比</p>
    </div>

    <!-- 数据集选择 -->
    <el-card shadow="never" class="select-card">
      <el-form label-width="100px">
        <el-form-item label="选择数据集">
          <el-select v-model="selectedDatasets" multiple :max="4" placeholder="选择 2-4 个数据集" style="width: 100%">
            <el-option v-for="ds in datasets" :key="ds.id" :label="ds.name" :value="ds.id" />
          </el-select>
          <div class="select-hint">已选 {{ selectedDatasets.length }} 个，需要 2-4 个</div>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" :disabled="selectedDatasets.length < 2" @click="doCompare" :loading="comparing">
            {{ comparing ? '分析中...' : '开始对比' }}
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 对比结果 -->
    <div v-if="compareResult" class="compare-result fade-in">
      <el-row :gutter="16">
        <el-col v-for="(ds, i) in compareResult.datasets" :key="i" :span="24/compareResult.datasets.length">
          <el-card shadow="never" class="ds-card">
            <template #header>
              <div class="ds-card-header">
                <DomainBadge :domain="ds.domain" />
                <span>{{ ds.name }}</span>
              </div>
            </template>
            <div class="ds-stats">
              <div v-for="(v, k) in ds.stats" :key="k" class="stat-item">
                <span class="stat-label">{{ k }}</span>
                <span class="stat-value">{{ v }}</span>
              </div>
            </div>
          </el-card>
        </el-col>
      </el-row>

      <el-card shadow="never" class="diff-card">
        <template #header>
          <span>维度差异对比</span>
        </template>
        <el-table :data="compareResult.diffs" border stripe>
          <el-table-column prop="dimension" label="维度" />
          <el-table-column v-for="(ds, i) in compareResult.datasets" :key="i" :label="ds.name" min-width="120">
            <template #default="{ row }">
              <span :class="{ highlight: row.isHighlight }">{{ row.values[i] || '-' }}</span>
            </template>
          </el-table-column>
        </el-table>
      </el-card>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { ElMessage } from 'element-plus'
import importApi from '@/api/import'
import DomainBadge from '@/components/DomainBadge.vue'
import { usePageData } from '@/composables/usePageData'

const selectedDatasets = ref([])
const comparing = ref(false)
const compareResult = ref(null)

// 数据集列表（120s 缓存，路由切换自动加载）
const { data: datasets } = usePageData(
  async () => {
    const res = await importApi.getDatasets()
    const all = Array.isArray(res.data) ? res.data : (res.data.results || [])
    return all.filter(d => d.status === 'completed')
  },
  { staleTime: 120000, initialValue: [] }
)

async function doCompare() {
  if (selectedDatasets.value.length < 2) return
  comparing.value = true
  try {
    const items = await Promise.all(
      selectedDatasets.value.map(async (id) => {
        const res = await importApi.getDataset(id)
        return res.data
      })
    )

    compareResult.value = {
      datasets: items.map((d) => ({
        name: d.name,
        domain: d.domain,
        stats: {
          '行数': d.row_count.toLocaleString(),
          '列数': d.column_count,
          '质量分': Math.round(d.quality_score),
          '格式': d.file_type,
        },
      })),
      diffs: [
        { dimension: '数据量', values: items.map(d => d.row_count.toLocaleString() + ' 行'), isHighlight: true },
        { dimension: '字段数', values: items.map(d => d.column_count + ' 列'), isHighlight: true },
        { dimension: '质量评分', values: items.map(d => Math.round(d.quality_score) + ' 分'), isHighlight: false },
        { dimension: '数据领域', values: items.map(d => d.domain), isHighlight: true },
      ],
    }
  } catch (e) {
    ElMessage.error('对比分析失败')
  } finally {
    comparing.value = false
  }
}
</script>

<style scoped>
@import './page-shared.css';
.select-card { margin-bottom: 16px; }
.select-hint { font-size: 12px; color: var(--text-secondary, #6b7280); margin-top: 4px; }
.compare-result { animation: fadeIn 0.3s ease; }
.ds-card { margin-bottom: 16px; }
.ds-card-header { display: flex; align-items: center; gap: 8px; }
.ds-stats { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }
.stat-item { text-align: center; padding: 8px; background: var(--bg-secondary, #f8fafc); border-radius: 6px; }
.stat-label { display: block; font-size: 11px; color: var(--text-secondary, #6b7280); }
.stat-value { display: block; font-size: 16px; font-weight: 600; color: var(--text-primary, #1f2937); margin-top: 2px; }
.diff-card { margin-top: 16px; }
.highlight { font-weight: 600; color: var(--color-primary, #22d3ee); }
.fade-in { animation: fadeIn 0.3s ease; }
@keyframes fadeIn { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: translateY(0); } }
</style>
