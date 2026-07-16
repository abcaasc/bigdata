<template>
  <div class="data-preview-table">
    <div class="preview-header">
      <span class="preview-title">数据预览</span>
      <span class="preview-info">{{ rows.length }} 行 / {{ columns.length }} 列</span>
    </div>
    <el-table :data="rows.slice(0, 50)" border stripe max-height="400" size="small">
      <el-table-column
        v-for="col in columns"
        :key="col.name"
        :prop="col.name"
        :label="col.name"
        min-width="120"
        show-overflow-tooltip
      >
        <template #default="{ row }">
          {{ formatValue(row[col.name]) }}
        </template>
      </el-table-column>
    </el-table>
    <div class="preview-footer" v-if="rows.length > 50">
      仅显示前 50 行，共 {{ rows.length }} 行
    </div>
  </div>
</template>

<script setup>
const props = defineProps({
  columns: { type: Array, default: () => [] },
  rows: { type: Array, default: () => [] },
})

function formatValue(val) {
  if (val === null || val === undefined || val === '') return '-'
  return val
}
</script>

<style scoped>
.data-preview-table { margin-top: 8px; }
.preview-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px; }
.preview-title { font-weight: 600; color: var(--text-primary, #1f2937); }
.preview-info { font-size: 12px; color: var(--text-secondary, #6b7280); }
.preview-footer { text-align: center; color: var(--text-tertiary, #9ca3af); font-size: 12px; padding: 8px; }
</style>
