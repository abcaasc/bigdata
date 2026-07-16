<template>
  <el-dialog v-model="visible" :title="title" width="70%" top="5vh" destroy-on-close @closed="emit('update:modelValue', false)">
    <template v-if="loading">
      <el-skeleton :rows="6" animated />
    </template>
    <template v-else-if="detailData">
      <el-descriptions :column="3" border size="small" style="margin-bottom:16px">
        <el-descriptions-item label="名称">{{ detailData.name }}</el-descriptions-item>
        <el-descriptions-item label="格式">{{ detailData.file_type || '-' }}</el-descriptions-item>
        <el-descriptions-item label="领域">{{ detailData.domain_display || detailData.domain || '-' }}</el-descriptions-item>
        <el-descriptions-item label="行数">{{ detailData.row_count?.toLocaleString() || '-' }}</el-descriptions-item>
        <el-descriptions-item label="列数">{{ detailData.column_count || '-' }}</el-descriptions-item>
        <el-descriptions-item label="质量评分">{{ detailData.quality_score ? Math.round(detailData.quality_score)+'分' : '-' }}</el-descriptions-item>
        <el-descriptions-item label="状态">
          <el-tag :type="detailData.status==='completed'?'success':'info'" size="small">{{ detailData.status_display || detailData.status }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="创建时间">{{ formatDate(detailData.created_at) }}</el-descriptions-item>
      </el-descriptions>

      <h4 style="margin: 12px 0 8px;font-size:14px;color:#0f172a">字段结构</h4>
      <el-table v-if="fieldSchema.length" :data="fieldSchema" stripe size="small" max-height="300">
        <el-table-column prop="name" label="字段名" min-width="120" />
        <el-table-column prop="type" label="类型" width="90" />
        <el-table-column prop="count" label="非空值" width="100">
          <template #default="{row}">{{ row.count?.toLocaleString() || '-' }}</template>
        </el-table-column>
        <el-table-column prop="null_count" label="空值数" width="90">
          <template #default="{row}">{{ row.null_count ?? '-' }}</template>
        </el-table-column>
      </el-table>
    </template>
    <template v-else>
      <el-empty description="暂无详细数据" />
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, watch } from 'vue'
import importApi from '@/api/import'

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  datasetId: { type: [Number, String], default: null },
  name: { type: String, default: '' },
})
const emit = defineEmits(['update:modelValue'])

const visible = ref(false)
const title = ref('')
const loading = ref(false)
const detailData = ref(null)
const fieldSchema = ref([])

watch(() => props.modelValue, (v) => {
  visible.value = v
  if (v && props.datasetId) loadDetail()
})

watch(visible, (v) => { if (!v) emit('update:modelValue', false) })

async function loadDetail() {
  loading.value = true
  title.value = `详情 - ${props.name || '数据集'}`
  try {
    const res = await importApi.getDataset(props.datasetId)
    detailData.value = res.data
    fieldSchema.value = res.data.field_schema || []
  } catch { detailData.value = null }
  finally { loading.value = false }
}

function formatDate(d) {
  return d ? new Date(d).toLocaleString('zh-CN', { hour12: false }) : '-'
}
</script>
