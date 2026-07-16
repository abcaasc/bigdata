<template>
  <div class="domain-badge" :class="domain">
    <el-tag :type="tagType" effect="dark" size="small">
      {{ label }}
    </el-tag>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  domain: { type: String, default: 'general' },
})

const domainMap = {
  ecommerce: { label: '电商', type: 'success' },
  weather: { label: '气候', type: 'primary' },
  finance: { label: '金融', type: 'warning' },
  education: { label: '教育', type: 'info' },
  medical: { label: '医疗', type: 'danger' },
  general: { label: '通用', type: '' },
}

const label = computed(() => domainMap[props.domain]?.label || '通用')
const tagType = computed(() => domainMap[props.domain]?.type || '')
</script>

<style scoped>
.domain-badge { display: inline-block; }
</style>
