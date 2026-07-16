<template>
  <div class="page-container">
    <div class="page-header">
      <h2 class="page-title">数据导入中心</h2>
      <p class="page-desc">上传多格式数据文件，自动识别领域，智能导入</p>
    </div>

    <!-- 步骤条 -->
    <el-steps :active="step" align-center class="import-steps">
      <el-step title="选择文件" description="拖拽或点击上传" />
      <el-step title="数据预览" description="查看字段与质量" />
      <el-step title="智能识别" description="领域与字段映射" />
      <el-step title="导入完成" description="结果与报告" />
    </el-steps>

    <!-- Step 1: 文件选择 -->
    <div v-show="step === 0" class="step-content fade-in">
      <FileUploader @files-selected="onFilesSelected" />
      <div v-if="fileList.length" class="file-list">
        <div v-for="(f, i) in fileList" :key="i" class="file-item">
          <el-icon><Document /></el-icon>
          <span class="file-name">{{ f.name }}</span>
          <span class="file-size">{{ formatSize(f.size) }}</span>
          <el-button type="danger" :icon="Delete" text @click="fileList.splice(i, 1)" />
        </div>
        <el-button type="primary" class="next-btn" @click="uploadFiles" :loading="uploading">
          {{ uploading ? '上传中...' : '开始上传' }}
        </el-button>
      </div>
    </div>

    <!-- Step 2: 数据预览 -->
    <div v-show="step === 1" class="step-content fade-in">
      <div class="preview-quality" v-if="quality">
        <QualityGauge :score="quality.score" :info="quality" />
      </div>
      <DataPreviewTable v-if="previewData" :columns="previewData.columns" :rows="previewData.rows" />
      <div class="step-actions">
        <el-button @click="step = 0">返回</el-button>
        <el-button type="primary" @click="step = 2">下一步</el-button>
      </div>
    </div>

    <!-- Step 3: 智能识别 -->
    <div v-show="step === 2" class="step-content fade-in">
      <el-form label-width="120px">
        <el-form-item label="识别领域">
          <div class="domain-select">
            <DomainBadge v-if="domainResult?.detected_domain" :domain="domainResult.detected_domain" />
            <el-tag v-if="domainResult" size="small" type="info">
              置信度 {{ (domainResult.confidence * 100).toFixed(0) }}%
            </el-tag>
            <el-select v-model="selectedDomain" class="domain-selector">
              <el-option label="电商" value="ecommerce" />
              <el-option label="气候" value="weather" />
              <el-option label="金融" value="finance" />
              <el-option label="教育" value="education" />
              <el-option label="医疗" value="medical" />
              <el-option label="通用" value="general" />
            </el-select>
          </div>
        </el-form-item>
        <el-form-item label="推荐可视化">
          <span class="viz-hint">{{ domainResult?.recommended_visualizations || '-' }}</span>
        </el-form-item>
      </el-form>

      <div class="field-mapping-section" v-if="fieldMappings.length">
        <h4 class="section-title">字段映射</h4>
        <FieldMapper :mappings="fieldMappings" />
      </div>

      <div class="step-actions">
        <el-button @click="step = 1">返回</el-button>
        <el-button type="primary" @click="confirmImport" :loading="importing">
          {{ importing ? '导入中...' : '确认导入' }}
        </el-button>
      </div>
    </div>

    <!-- Step 4: 导入完成 -->
    <div v-show="step === 3" class="step-content fade-in">
      <el-result
        :icon="importError ? 'error' : 'success'"
        :title="importError ? '导入失败' : '导入成功'"
        :sub-title="importError || `成功导入 ${taskResult?.success_count || 0} 行数据`"
      >
        <template #extra>
          <el-button type="primary" @click="viewDataset">查看数据集</el-button>
          <el-button @click="reset">继续导入</el-button>
        </template>
      </el-result>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { Document, Delete } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import importApi from '@/api/import'
import FileUploader from '@/components/FileUploader.vue'
import DataPreviewTable from '@/components/DataPreviewTable.vue'
import FieldMapper from '@/components/FieldMapper.vue'
import DomainBadge from '@/components/DomainBadge.vue'
import QualityGauge from '@/components/QualityGauge.vue'

const router = useRouter()
const step = ref(0)
const fileList = ref([])
const uploading = ref(false)
const importing = ref(false)
const importError = ref('')
const currentTaskId = ref(null)
const currentDatasetId = ref(null)
const previewData = ref(null)
const quality = ref(null)
const domainResult = ref(null)
const selectedDomain = ref('general')
const fieldMappings = ref([])
const taskResult = ref(null)

function formatSize(bytes) {
  if (bytes < 1024) return bytes + 'B'
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + 'KB'
  return (bytes / 1024 / 1024).toFixed(1) + 'MB'
}

function onFilesSelected(files) {
  fileList.value = files
}

async function uploadFiles() {
  if (!fileList.value.length) return
  uploading.value = true
  try {
    const file = fileList.value[0]
    const res = await importApi.uploadFile(file, file.name)
    currentTaskId.value = res.data.task_id
    currentDatasetId.value = res.data.dataset_id

    // 预览
    const previewRes = await importApi.previewData(res.data.task_id)
    previewData.value = previewRes.data
    quality.value = previewRes.data.quality

    // 领域识别
    const domainRes = await importApi.classifyDomain(res.data.task_id)
    domainResult.value = domainRes.data
    selectedDomain.value = domainRes.data.detected_domain || 'general'

    // 字段检测
    const fieldRes = await importApi.detectFields(res.data.task_id)
    fieldMappings.value = (fieldRes.data.fields || []).map((f) => ({
      ...f,
      is_skipped: false,
    }))

    step.value = 1
    ElMessage.success('上传成功')
  } catch (e) {
    ElMessage.error('上传失败: ' + (e.response?.data?.error || e.message))
  } finally {
    uploading.value = false
  }
}

async function confirmImport() {
  if (!currentTaskId.value) return
  importing.value = true
  importError.value = ''
  try {
    const mappings = fieldMappings.value
      .filter((m) => !m.is_skipped)
      .map((m) => ({
        source_field: m.source_field,
        data_type: m.detected_type,
      }))
    const res = await importApi.confirmImport(currentTaskId.value, selectedDomain.value, mappings)
    taskResult.value = res.data
    step.value = 3
    ElMessage.success('导入完成')
  } catch (e) {
    importError.value = e.response?.data?.error || e.message
    step.value = 3
  } finally {
    importing.value = false
  }
}

function viewDataset() {
  router.push('/datasets')
}

function reset() {
  step.value = 0
  fileList.value = []
  previewData.value = null
  quality.value = null
  domainResult.value = null
  fieldMappings.value = []
  taskResult.value = null
  currentTaskId.value = null
  currentDatasetId.value = null
  importError.value = ''
}
</script>

<style scoped>
.import-steps { margin: 24px 0 32px; }
.step-content { max-width: 900px; margin: 0 auto; }
.file-list { margin-top: 16px; }
.file-item { display: flex; align-items: center; gap: 12px; padding: 12px 16px; background: var(--bg-card, #fff); border-radius: 8px; margin-bottom: 8px; border: 1px solid var(--border-color, #e5e7eb); }
.file-name { flex: 1; font-weight: 500; }
.file-size { color: var(--text-secondary, #6b7280); font-size: 13px; }
.next-btn { margin-top: 16px; }
.preview-quality { margin-bottom: 16px; }
.domain-select { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; }
.domain-selector { width: 140px; }
.viz-hint { color: var(--color-primary, #22d3ee); font-size: 13px; }
.section-title { font-weight: 600; margin: 16px 0 8px; color: var(--text-primary, #1f2937); }
.step-actions { display: flex; justify-content: center; gap: 12px; margin-top: 24px; padding: 16px; }
.fade-in { animation: fadeIn 0.3s ease; }
@keyframes fadeIn { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: translateY(0); } }
</style>
