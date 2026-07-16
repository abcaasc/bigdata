<template>
  <div class="field-mapper">
    <el-table :data="mappings" border size="small">
      <el-table-column label="源字段" prop="source_field" min-width="140" />
      <el-table-column label="数据类型" min-width="100">
        <template #default="{ row }">
          <el-tag size="small">{{ row.detected_type }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="示例值" min-width="160">
        <template #default="{ row }">
          <span class="sample-values">{{ row.sample_values?.join(', ') || '-' }}</span>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="80">
        <template #default="{ row }">
          <el-switch
            v-model="row.is_skipped"
            size="small"
            active-text="跳过"
            inactive-text="导入"
          />
        </template>
      </el-table-column>
    </el-table>
  </div>
</template>

<script setup>
const props = defineProps({
  mappings: { type: Array, default: () => [] },
})
</script>

<style scoped>
.field-mapper { margin-top: 8px; }
.sample-values { font-size: 12px; color: var(--text-secondary, #6b7280); }
</style>
