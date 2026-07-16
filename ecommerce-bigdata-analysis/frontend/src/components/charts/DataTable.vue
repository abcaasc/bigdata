<template>
  <ChartWrapper :title="title" :size="size" chart-type="table" :height="'300px'">
    <el-table :data="rows" border stripe size="small" max-height="280" style="width:100%">
      <el-table-column v-for="col in columns" :key="col" :prop="col" :label="col" min-width="100" show-overflow-tooltip />
    </el-table>
  </ChartWrapper>
</template>

<script setup>
import { computed } from 'vue'
import ChartWrapper from './ChartWrapper.vue'

const props = defineProps({
  title: { type: String, default: '' },
  size: { type: String, default: 'medium' },
  data: { type: Object, default: () => ({}) },
})

const columns = computed(() => props.data.columns || [])
const rows = computed(() => (props.data.rows || []).slice(0, 50))
</script>
