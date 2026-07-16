<template>
  <div class="test-page">
    <el-result icon="success" title="Vue 3 + Element Plus 正常运行">
      <template #extra>
        <p>路由参数: {{ $route.path }}</p>
        <el-button type="primary" @click="testApi">测试API</el-button>
        <p v-if="apiResult">API结果: {{ apiResult }}</p>
      </template>
    </el-result>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import importApi from '@/api/import'

const apiResult = ref('')

async function testApi() {
  try {
    const res = await importApi.getDatasets()
    apiResult.value = `成功! 获取到 ${Array.isArray(res.data) ? res.data.length : '?'} 个数据集`
  } catch (e) {
    apiResult.value = '失败: ' + (e.message || e)
  }
}
</script>
