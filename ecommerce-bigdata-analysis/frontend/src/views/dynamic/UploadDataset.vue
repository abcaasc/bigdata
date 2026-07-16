<template>
  <div class="page-layout">
    <div class="pg-header">
      <div>
        <h2 class="pg-title">数据上传</h2>
        <p class="pg-desc">上传 CSV / Excel / JSON / Parquet 文件，自动识别字段与领域</p>
      </div>
    </div>

    <!-- ====== 步骤条 ====== -->
    <el-steps :active="step" align-center class="upload-steps">
      <el-step title="选择文件" description="拖拽或点击上传" />
      <el-step title="数据预览" description="查看前100行" />
      <el-step title="字段识别" description="确认字段角色与领域" />
      <el-step :title="isBigDataMode ? '大数据分析' : '导入完成'"
               :description="isBigDataMode ? 'HDFS+Spark分析' : '结果反馈'" />
    </el-steps>

    <!-- ====== Step 0: 文件选择 ====== -->
    <div v-show="step === 0" class="step-content fade-in">
      <!-- 大数据模式选择 -->
      <el-card shadow="never" class="mode-select-card">
        <div class="mode-toggle">
          <div class="mode-info">
            <el-icon :size="28" :color="isBigDataMode ? '#e6a23c' : '#22d3ee'">
              <template v-if="isBigDataMode"><DataAnalysis /></template>
              <template v-else><UploadFilled /></template>
            </el-icon>
            <div>
              <div class="mode-title">
                {{ isBigDataMode ? '大数据模式 (HDFS + PySpark)' : '本地处理模式' }}
              </div>
              <div class="mode-desc">
                {{ isBigDataMode
                  ? '文件将通过 Hadoop HDFS 存储，PySpark 集群分析，适合 GB 级大数据'
                  : '文件在后端服务器本地处理，适合小于 1GB 的文件' }}
              </div>
            </div>
          </div>
          <el-switch
            v-model="isBigDataMode"
            active-text="大数据"
            inactive-text="本地"
            active-color="#e6a23c"
            inactive-color="#22d3ee"
            size="large"
            @change="onModeChange"
          />
        </div>
        <div v-if="selectedFile && selectedFile.size >= 1 * 1024 * 1024 * 1024" class="size-hint">
          <el-alert
            :title="`文件大小: ${(selectedFile.size / 1024 / 1024 / 1024).toFixed(2)}GB，建议使用大数据模式`"
            type="warning"
            :closable="false"
            show-icon
          />
        </div>
      </el-card>

      <el-upload
        drag
        :auto-upload="false"
        :on-change="onFileChange"
        :on-remove="onFileRemove"
        :file-list="fileList"
        :accept="isBigDataMode ? '.csv,.tsv,.txt' : '.csv,.xlsx,.xls,.json,.parquet'"
        multiple
        class="upload-area"
      >
        <el-icon class="upload-icon" :size="48"><UploadFilled /></el-icon>
        <div class="upload-text">
          <span>将文件拖拽到此处，或 <em>点击选择文件</em></span>
        </div>
        <template #tip>
          <div class="upload-tip">
            {{ isBigDataMode
              ? '大数据模式仅支持 CSV/TSV/TXT 格式'
              : '支持格式: CSV、Excel (.xlsx/.xls)、JSON、Parquet' }}
          </div>
        </template>
      </el-upload>

      <div v-if="fileList.length" class="selected-files">
        <div v-for="(f, i) in fileList" :key="i" class="file-item">
          <el-icon><Document /></el-icon>
          <span class="file-name">{{ f.name }}</span>
          <span class="file-size">{{ formatSize(f.size) }}</span>
          <el-tag v-if="f.size >= 1 * 1024 * 1024 * 1024" type="warning" size="small" effect="dark">大数据</el-tag>
          <el-button type="danger" :icon="Delete" text @click="removeFile(i)" />
        </div>
        <el-button
          type="primary"
          size="large"
          class="upload-btn"
          @click="startUpload"
          :loading="uploading"
        >
          {{ uploading ? '上传中...' : '开始上传' }}
        </el-button>
      </div>
    </div>

    <!-- ====== Step 1: 数据预览（仅普通模式） ====== -->
    <div v-if="!isBigDataMode" v-show="step === 1" class="step-content fade-in">
      <el-card shadow="never" class="preview-summary" v-if="previewInfo">
        <el-descriptions :column="4" size="small" border>
          <el-descriptions-item label="总行数">{{ previewInfo.total_rows }}</el-descriptions-item>
          <el-descriptions-item label="总列数">{{ previewInfo.columns?.length }}</el-descriptions-item>
          <el-descriptions-item label="数据大小">{{ formatSize(previewInfo.file_size) }}</el-descriptions-item>
          <el-descriptions-item label="文件格式">{{ previewInfo.file_type?.toUpperCase() }}</el-descriptions-item>
        </el-descriptions>
      </el-card>
      <DataPreviewTable
        v-if="previewData"
        :columns="previewData.columns || []"
        :rows="previewData.rows || []"
      />
      <div class="preview-note" v-if="previewInfo?.total_rows > 100">
        仅显示前 100 行，共 {{ previewInfo.total_rows }} 行
      </div>
      <div class="step-actions">
        <el-button @click="step = 0">返回</el-button>
        <el-button type="primary" @click="step = 2">下一步：字段识别</el-button>
      </div>
    </div>

    <!-- ====== Step 2: 字段识别（仅普通模式） ====== -->
    <div v-if="!isBigDataMode" v-show="step === 2" class="step-content fade-in">
      <el-form label-width="120px">
        <el-form-item label="业务领域">
          <div class="domain-display">
            <el-tag v-if="domainResult?.detected_domain" type="success" size="large" class="domain-tag">
              {{ domainResult.detected_domain }}
            </el-tag>
            <el-tag v-if="domainResult?.confidence" type="info" size="small">
              置信度 {{ (domainResult.confidence * 100).toFixed(0) }}%
            </el-tag>
            <el-select v-model="selectedDomain" placeholder="手动选择领域" class="domain-select">
              <el-option label="电商" value="ecommerce" />
              <el-option label="气候" value="weather" />
              <el-option label="金融" value="finance" />
              <el-option label="教育" value="education" />
              <el-option label="医疗" value="medical" />
              <el-option label="通用" value="general" />
            </el-select>
          </div>
        </el-form-item>
        <el-form-item label="字段映射">
          <el-table :data="fieldMappings" border size="small" max-height="400">
            <el-table-column prop="source_field" label="原始字段" min-width="150" />
            <el-table-column prop="detected_type" label="检测类型" width="120">
              <template #default="{ row }">
                <el-tag :type="row.detected_type === 'numeric' ? 'primary' : 'info'" size="small">
                  {{ row.detected_type }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="role" label="字段角色" width="140">
              <template #default="{ row }">
                <el-select v-model="row.role" size="small" placeholder="选择角色">
                  <el-option label="维度" value="dimension" />
                  <el-option label="度量" value="measure" />
                  <el-option label="时间" value="time" />
                  <el-option label="标签" value="label" />
                  <el-option label="忽略" value="ignore" />
                </el-select>
              </template>
            </el-table-column>
            <el-table-column prop="sample_values" label="示例值" min-width="200" show-overflow-tooltip>
              <template #default="{ row }">
                {{ (row.sample_values || []).slice(0, 3).join(', ') }}
              </template>
            </el-table-column>
          </el-table>
        </el-form-item>
      </el-form>
      <div class="step-actions">
        <el-button @click="step = 1">返回</el-button>
        <el-button type="primary" @click="confirmImport" :loading="importing">
          {{ importing ? '导入中...' : '确认导入' }}
        </el-button>
      </div>
      <div v-if="importing" class="import-progress-wrap">
        <el-progress :percentage="importProgress" :stroke-width="8" striped striped-flow />
        <p class="import-progress-text">
          {{ importProgress < 50 ? '正在分析数据...' : importProgress < 90 ? '正在导入数据库...' : '即将完成...' }}
        </p>
      </div>
    </div>

    <!-- ====== Big Data Mode 预览页 ====== -->
    <div v-if="isBigDataMode && bigDataPreview && bigDataStatus === 'preview_ready'" class="step-content fade-in">
      <el-card shadow="never" class="preview-summary" v-if="bigDataPreview">
        <el-descriptions :column="4" size="small" border>
          <el-descriptions-item label="总行数">{{ bigDataPreview.total_preview }}+</el-descriptions-item>
          <el-descriptions-item label="总列数">{{ bigDataPreview.columns?.length }}</el-descriptions-item>
          <el-descriptions-item label="数据大小">{{ formatSize(fileSizeBytes) }}</el-descriptions-item>
          <el-descriptions-item label="文件格式">CSV (大数据)</el-descriptions-item>
        </el-descriptions>
      </el-card>
      <DataPreviewTable
        v-if="bigDataPreview"
        :columns="bigDataPreview.columns || []"
        :rows="bigDataPreview.rows || []"
      />
      <div class="preview-note">仅显示前 {{ bigDataPreview.total_preview }} 行，共 {{ bigDataPreview.total_preview }}+ 行</div>
      <div class="step-actions">
        <el-button @click="cancelBigDataUpload">取消</el-button>
        <el-button type="danger" size="large" @click="startBigDataPipeline" :loading="bigDataPipelineStarting">
          <el-icon><DataAnalysis /></el-icon> 开始大数据分析
        </el-button>
      </div>
    </div>

    <!-- ====== Big Data Mode 进度页 ====== -->
    <div v-if="isBigDataMode && bigDataTaskId && bigDataStatus !== 'preview_ready'" class="step-content fade-in">
      <el-card shadow="never" class="bigdata-progress">
        <template #header>
          <div class="card-header">
            <span>大数据分析进度</span>
            <el-tag :type="bigDataStatus === 'completed' ? 'success' : bigDataStatus === 'failed' ? 'danger' : 'warning'">
              {{ statusText }}
            </el-tag>
          </div>
        </template>

        <!-- 进度条 -->
        <div class="bd-progress">
          <el-progress
            :percentage="bigDataProgress"
            :stroke-width="12"
            :status="bigDataStatus === 'failed' ? 'exception' : bigDataStatus === 'completed' ? 'success' : ''"
            striped
            striped-flow
          />
        </div>

        <!-- 状态信息 -->
        <div class="bd-status">
          <div class="bd-step" v-for="s in pipelineSteps" :key="s.key">
            <el-icon v-if="s.done" color="#67c23a"><SuccessFilled /></el-icon>
            <el-icon v-else-if="s.active" color="#e6a23c" class="loading-icon"><Loading /></el-icon>
            <el-icon v-else color="#909399"><CircleClose /></el-icon>
            <span :class="{ 'step-done': s.done, 'step-active': s.active }">{{ s.label }}</span>
          </div>
        </div>

        <div class="bd-message">{{ bigDataMessage }}</div>

        <!-- 完成后的操作 -->
        <div v-if="bigDataStatus === 'completed'" class="bd-actions">
          <el-divider />
          <div class="bd-result-info">
            <el-result icon="success" title="大数据分析完成" :sub-title="'分析结果已写入数据库'">
              <template #extra>
                <el-button type="primary" @click="viewDashboard">查看大屏仪表盘</el-button>
                <el-button @click="viewHDFS">浏览 HDFS 文件</el-button>
                <el-button @click="resetAll">继续上传</el-button>
              </template>
            </el-result>
          </div>
          <div class="bd-links">
            <el-space>
              <el-link type="primary" :href="hdfsUrl" target="_blank">
                <el-icon><Monitor /></el-icon> HDFS 管理
              </el-link>
              <el-link type="warning" :href="yarnUrl" target="_blank">
                <el-icon><Monitor /></el-icon> YARN 监控
              </el-link>
            </el-space>
          </div>
        </div>

        <!-- 失败时的操作 -->
        <div v-else-if="bigDataStatus === 'failed'" class="bd-actions">
          <el-button @click="resetAll">重新上传</el-button>
        </div>
      </el-card>
    </div>

    <!-- ====== Step 3 (普通模式): 导入完成 ====== -->
    <div v-if="!isBigDataMode" v-show="step === 3" class="step-content fade-in">
      <el-result
        :icon="importError ? 'error' : 'success'"
        :title="importError ? '导入失败' : '导入成功'"
        :sub-title="importError || `成功导入 ${taskResult?.success_count || 0} 行数据`"
      >
        <template #extra>
          <el-button type="primary" @click="viewDataset">查看数据集</el-button>
          <el-button @click="resetAll">继续上传</el-button>
        </template>
      </el-result>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { useRouter } from 'vue-router'
import {
  UploadFilled, Document, Delete, SuccessFilled,
  Loading, CircleClose, DataAnalysis, Monitor
} from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import importApi from '@/api/import'
import DataPreviewTable from '@/components/DataPreviewTable.vue'

const router = useRouter()

// ====== 步骤与状态 ======
const step = ref(0)
const fileList = ref([])
const pendingFile = ref(null)
const uploading = ref(false)
const importing = ref(false)
const importError = ref('')
const importProgress = ref(0)
let progressTimer = null
const currentTaskId = ref(null)
const currentDatasetId = ref(null)

// 普通模式结果
const previewInfo = ref(null)
const previewData = ref(null)
const domainResult = ref(null)
const selectedDomain = ref('general')
const fieldMappings = ref([])
const taskResult = ref(null)

// 大数据模式状态
const isBigDataMode = ref(false)
const bigDataTaskId = ref(null)
const bigDataProgress = ref(0)
const bigDataStatus = ref('')
const bigDataMessage = ref('')
const bigDataPreview = ref(null)
const fileSizeBytes = ref(0)
const hdfsUrl = ref('http://localhost:9870')
const yarnUrl = ref('http://localhost:8088')
let bigDataTimer = null
const selectedFile = ref(null)

// 管道步骤定义
const pipelineSteps = computed(() => [
  { key: 'upload', label: '保存文件 & 上传 HDFS', done: bigDataProgress.value >= 15, active: bigDataProgress.value >= 5 && bigDataProgress.value < 15 },
  { key: 'upload_hdfs', label: '文件上传到 HDFS', done: bigDataProgress.value >= 30, active: bigDataProgress.value >= 15 && bigDataProgress.value < 30 },
  { key: 'analyze', label: 'PySpark 大数据分析', done: bigDataProgress.value >= 70, active: bigDataProgress.value >= 30 && bigDataProgress.value < 70 },
  { key: 'save', label: '结果写入数据库', done: bigDataProgress.value >= 100, active: bigDataProgress.value >= 70 && bigDataProgress.value < 100 },
  { key: 'done', label: '分析完成', done: bigDataProgress.value >= 100, active: false },
])

const statusText = computed(() => {
  const map = {
    uploading: '上传中',
    hdfs_uploading: '上传到 HDFS',
    analyzing: 'PySpark 分析中',
    saving_results: '写入数据库',
    completed: '已完成',
    failed: '失败',
    partial: '部分完成',
  }
  return map[bigDataStatus.value] || bigDataStatus.value
})

/** 格式化文件大小 */
function formatSize(bytes) {
  if (!bytes) return '0B'
  if (bytes < 1024) return bytes + 'B'
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + 'KB'
  if (bytes < 1024 * 1024 * 1024) return (bytes / 1024 / 1024).toFixed(1) + 'MB'
  return (bytes / 1024 / 1024 / 1024).toFixed(2) + 'GB'
}

/** 上传模式切换 */
function onModeChange(val) {
  if (val && pendingFile.value && pendingFile.value.size < 1024 * 1024 * 1024) {
    ElMessage.info('大数据模式适合 ≥1GB 的文件，小于 1GB 建议使用本地模式')
  }
  fileList.value = []
  pendingFile.value = null
}

/** 文件选择 */
function onFileChange(uploadFile) {
  const raw = uploadFile.raw
  if (raw) {
    pendingFile.value = raw
    selectedFile.value = raw
    if (!fileList.value.find(f => f.uid === uploadFile.uid)) {
      fileList.value.push(uploadFile)
    }
    // 自动判断是否 ≥1GB
    if (raw.size >= 1024 * 1024 * 1024 && !isBigDataMode.value) {
      isBigDataMode.value = true
      ElMessage.warning('文件超过 1GB，已自动切换为大数据模式')
    }
  }
}

function onFileRemove(uploadFile) {
  fileList.value = fileList.value.filter(f => f.uid !== uploadFile.uid)
  if (pendingFile.value && (pendingFile.value.name === uploadFile.name || !uploadFile.raw)) {
    pendingFile.value = null
    selectedFile.value = null
  }
}

function removeFile(index) {
  const removed = fileList.value[index]
  fileList.value.splice(index, 1)
  if (removed && pendingFile.value && pendingFile.value.name === removed.name) {
    pendingFile.value = null
    selectedFile.value = null
  }
}

/** 开始上传 */
async function startUpload() {
  const file = pendingFile.value
  if (!file) {
    ElMessage.warning('请先选择文件')
    return
  }

  if (isBigDataMode.value) {
    await startBigDataUpload(file)
  } else {
    await startNormalUpload(file)
  }
}

/** 大数据上传（仅上传 + 预览） */
async function startBigDataUpload(file) {
  uploading.value = true
  try {
    const res = await importApi.bigdataUpload(file, file.name)
    bigDataTaskId.value = res.data.task_id
    currentTaskId.value = res.data.task_id
    currentDatasetId.value = res.data.dataset_id
    fileSizeBytes.value = res.data.file_size || file.size

    // 显示预览数据
    if (res.data.preview) {
      bigDataPreview.value = res.data.preview
      bigDataStatus.value = 'preview_ready'
      bigDataMessage.value = '请预览数据后，点击"开始大数据分析"'
      if (res.data.preview.columns?.length > 0) {
        ElMessage.success('文件已上传，请预览并确认分析')
      } else {
        ElMessage.info('文件已上传，预览数据可能不完整，仍可继续分析')
      }
    } else {
      // 没有预览数据则直接进入分析
      bigDataPipelineStarting.value = true
      await doStartBigDataPipeline()
    }
  } catch (e) {
    const errMsg = e.response?.data?.error || e.response?.data?.message || e.message || '未知错误'
    if (e.response?.data?.suggest_small_mode) {
      isBigDataMode.value = false
      ElMessage.info('文件不足 1GB，已切换为普通模式，请重新上传')
    } else {
      ElMessage.error('大数据上传失败: ' + errMsg)
    }
  } finally {
    uploading.value = false
  }
}

/** 开始大数据分析（预览确认后触发） */
const bigDataPipelineStarting = ref(false)

async function startBigDataPipeline() {
  bigDataPipelineStarting.value = true
  bigDataPreview.value = null
  await doStartBigDataPipeline()
}

async function doStartBigDataPipeline() {
  try {
    const res = await importApi.bigdataStartPipeline(currentTaskId.value)
    bigDataStatus.value = 'uploading'
    bigDataProgress.value = 10
    bigDataMessage.value = '正在启动大数据分析...'

    // 启动轮询
    bigDataTimer = setInterval(pollBigDataStatus, 3000)
  } catch (e) {
    bigDataStatus.value = 'failed'
    bigDataMessage.value = '启动分析失败: ' + (e.response?.data?.error || e.message)
    ElMessage.error('启动大数据分析失败')
  } finally {
    bigDataPipelineStarting.value = false
  }
}

/** 取消大数据上传 */
function cancelBigDataUpload() {
  bigDataTaskId.value = null
  bigDataPreview.value = null
  bigDataStatus.value = ''
  bigDataProgress.value = 0
  bigDataMessage.value = ''
  bigDataPipelineStarting.value = false
  // 清理文件
  if (currentDatasetId.value) {
    importApi.deleteDataset(currentDatasetId.value).catch(() => {})
  }
  ElMessage.info('已取消上传')
  resetAll()
}

/** 轮询大数据状态（含重试上限） */
let bigDataPollCount = 0
const BIGDATA_POLL_MAX = 300 // 最长轮询 300次×3秒 = 15分钟

async function pollBigDataStatus() {
  if (!bigDataTaskId.value) return
  bigDataPollCount++
  if (bigDataPollCount > BIGDATA_POLL_MAX) {
    clearInterval(bigDataTimer)
    bigDataTimer = null
    bigDataStatus.value = 'timeout'
    bigDataMessage.value = '轮询超时，请检查后端任务状态'
    ElMessage.warning('大数据分析轮询超时，请刷新页面查看最新状态')
    return
  }
  try {
    const res = await importApi.bigdataTaskStatus(bigDataTaskId.value)
    const data = res.data
    bigDataProgress.value = data.progress || 0
    bigDataStatus.value = data.status
    bigDataMessage.value = data.message || ''
    if (data.hdfs_url) hdfsUrl.value = data.hdfs_url
    if (data.yarn_url) yarnUrl.value = data.yarn_url

    if (data.status === 'completed' || data.status === 'failed' || data.status === 'partial') {
      clearInterval(bigDataTimer)
      bigDataTimer = null
      if (data.status === 'completed') {
        bigDataProgress.value = 100
        bigDataMessage.value = data.message || '大数据分析已完成！'
        ElMessage.success('大数据分析完成，结果已存入数据库')
      } else if (data.status === 'partial') {
        bigDataMessage.value = data.message || '分析部分完成'
        ElMessage.warning('分析可能部分完成')
      } else {
        ElMessage.error('大数据分析失败: ' + data.message)
      }
    }
  } catch (e) {
    bigDataPollCount++
    if (bigDataPollCount > BIGDATA_POLL_MAX + 5) {
      clearInterval(bigDataTimer)
      bigDataTimer = null
      bigDataStatus.value = 'error'
      bigDataMessage.value = '轮询出错: ' + (e.response?.data?.error || e.message)
    }
  }
}

/** 普通上传 */
async function startNormalUpload(file) {
  uploading.value = true
  try {
    const uploadRes = await importApi.uploadFile(file, file.name)
    currentTaskId.value = uploadRes.data.task_id
    currentDatasetId.value = uploadRes.data.dataset_id

    const previewRes = await importApi.previewData(uploadRes.data.task_id)
    previewData.value = {
      columns: previewRes.data.columns || [],
      rows: (previewRes.data.rows || []).slice(0, 100),
    }
    previewInfo.value = {
      total_rows: previewRes.data.total_rows || previewRes.data.rows?.length || 0,
      columns: previewRes.data.columns || [],
      file_size: file.size,
      file_type: file.name.split('.').pop(),
    }

    const fieldRes = await importApi.detectFields(uploadRes.data.task_id)
    fieldMappings.value = (fieldRes.data.fields || []).map(f => ({
      ...f,
      role: f.role || (f.detected_type === 'numeric' ? 'measure' : 'dimension'),
    }))

    const domainRes = await importApi.classifyDomain(uploadRes.data.task_id)
    domainResult.value = domainRes.data
    selectedDomain.value = domainRes.data.detected_domain || 'general'

    step.value = 1
    ElMessage.success('文件上传成功，请预览数据')
  } catch (e) {
    const errMsg = e.response?.data?.error || e.response?.data?.message || e.message || '未知错误'
    ElMessage.error('上传失败: ' + errMsg)
  } finally {
    uploading.value = false
  }
}

/** 确认导入（普通模式） */
async function confirmImport() {
  if (!currentTaskId.value) return
  importing.value = true
  importError.value = ''
  importProgress.value = 0
  const taskId = currentTaskId.value

  importProgress.value = 10
  progressTimer = setInterval(async () => {
    try {
      const statusRes = await importApi.getTaskStatus(taskId)
      const d = statusRes.data
      importProgress.value = Math.min(d.progress || 50, 90)
      if (d.status === 'completed' || d.status === 'failed') {
        clearInterval(progressTimer)
        progressTimer = null
        if (d.status === 'completed') {
          taskResult.value = { success_count: d.success_count, error_count: d.error_count }
          step.value = 3
          importProgress.value = 100
          ElMessage.success('数据导入完成')
        } else {
          importError.value = d.error_log || '导入失败'
          step.value = 3
        }
        importing.value = false
      }
    } catch (_) {}
  }, 2000)

  try {
    const mappings = fieldMappings.value
      .filter(m => m.role !== 'ignore')
      .map(m => ({ source_field: m.source_field, data_type: m.detected_type, role: m.role }))
    await importApi.confirmImport(taskId, selectedDomain.value, mappings)
    importProgress.value = 50
  } catch (e) {
    if (progressTimer) { clearInterval(progressTimer); progressTimer = null }
    importError.value = e.response?.data?.error || e.message
    step.value = 3
    importing.value = false
  }
}

function viewDataset() {
  router.push('/datasets')
}

function viewDashboard() {
  router.push('/')
}

function viewHDFS() {
  window.open('http://localhost:9870', '_blank')
}

function resetAll() {
  step.value = 0
  fileList.value = []
  pendingFile.value = null
  selectedFile.value = null
  previewData.value = null
  previewInfo.value = null
  domainResult.value = null
  fieldMappings.value = []
  taskResult.value = null
  currentTaskId.value = null
  currentDatasetId.value = null
  importError.value = ''
  bigDataTaskId.value = null
  bigDataPreview.value = null
  fileSizeBytes.value = 0
  bigDataProgress.value = 0
  bigDataStatus.value = ''
  bigDataMessage.value = ''
  bigDataPipelineStarting.value = false
  if (bigDataTimer) { clearInterval(bigDataTimer); bigDataTimer = null }
  if (progressTimer) { clearInterval(progressTimer); progressTimer = null }
}
</script>

<style scoped>
@import '../page-shared.css';
.upload-steps { margin: 24px 0 32px; }
.step-content { max-width: 960px; margin: 0 auto; }

/* 模式切换 */
.mode-select-card { margin-bottom: 20px; }
.mode-toggle {
  display: flex; align-items: center; justify-content: space-between; gap: 16px;
}
.mode-info { display: flex; align-items: center; gap: 12px; }
.mode-title { font-size: 15px; font-weight: 600; color: var(--text-primary); }
.mode-desc { font-size: 12px; color: var(--text-tertiary); margin-top: 2px; }
.size-hint { margin-top: 12px; }

/* 上传区域 */
.upload-area { margin-bottom: 20px; }
.upload-icon { margin-bottom: 12px; color: var(--cyan-500); }
.upload-text { font-size: 14px; color: var(--text-tertiary); }
.upload-text em { color: var(--cyan-500); font-style: normal; font-weight: 600; }
.upload-tip { font-size: 12px; color: var(--text-muted); margin-top: 8px; }
.selected-files { margin-top: 16px; }
.file-item {
  display: flex; align-items: center; gap: 12px;
  padding: 12px 16px; background: var(--bg-card);
  border-radius: 8px; margin-bottom: 8px;
  border: 1px solid var(--border-default);
}
.file-name { flex: 1; font-weight: 500; }
.file-size { color: var(--text-tertiary); font-size: 13px; }
.upload-btn { margin-top: 12px; }

/* 大数据进度 */
.bigdata-progress {}
.card-header { display: flex; justify-content: space-between; align-items: center; }
.bd-progress { margin: 24px 0; }
.bd-status { margin: 20px 0; }
.bd-step {
  display: flex; align-items: center; gap: 10px;
  padding: 10px 16px; border-radius: 8px;
  margin-bottom: 8px; background: var(--bg-fill, #f8fafc);
}
.step-done { color: #67c23a; font-weight: 500; }
.step-active { color: #e6a23c; font-weight: 500; }
.loading-icon { animation: spin 1.5s linear infinite; }
@keyframes spin { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }
.bd-message { text-align: center; font-size: 14px; color: #64748b; padding: 12px; }
.bd-actions { margin-top: 16px; text-align: center; }
.bd-result-info { margin: 16px 0; }
.bd-links { text-align: center; margin-top: 12px; }

/* 导入进度 */
.import-progress-wrap { margin-top: 24px; text-align: center; }
.import-progress-text { font-size: 13px; color: #64748b; margin-top: 8px; }
.preview-summary { margin-bottom: 16px; }
.preview-note { text-align: center; color: var(--text-muted); font-size: 12px; padding: 8px; }
.domain-display { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; }
.domain-tag { font-size: 14px; padding: 6px 16px; }
.domain-select { width: 160px; }
.step-actions { display: flex; justify-content: center; gap: 12px; margin-top: 28px; padding: 16px; }
.fade-in { animation: fadeIn 0.3s ease; }
@keyframes fadeIn { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: translateY(0); } }
</style>
