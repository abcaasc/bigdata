<template>
  <div
    class="file-uploader"
    :class="{ 'is-dragover': dragover, 'is-disabled': disabled }"
    @drop.prevent="onDrop"
    @dragover.prevent="dragover = true"
    @dragleave.prevent="dragover = false"
    @click="triggerUpload"
  >
    <input
      ref="fileInput"
      type="file"
      :accept="accept"
      multiple
      style="display: none"
      @change="onFileChange"
    />
    <div class="upload-icon">
      <el-icon :size="48"><UploadFilled /></el-icon>
    </div>
    <div class="upload-text">
      <p class="main-text">拖拽文件到此处，或 <em>点击上传</em></p>
      <p class="sub-text">
        支持 .csv .xlsx .xls .json .parquet .tsv .txt 格式
      </p>
      <p class="limit-text" v-if="maxSize">单个文件不超过 {{ maxSize }}MB</p>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { UploadFilled } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'

const props = defineProps({
  accept: { type: String, default: '.csv,.xlsx,.xls,.json,.parquet,.tsv,.txt' },
  maxSize: { type: Number, default: 5120 },  // 5GB
  disabled: { type: Boolean, default: false },
})

const emit = defineEmits(['files-selected'])
const fileInput = ref(null)
const dragover = ref(false)

const allowedExtensions = ['csv', 'xlsx', 'xls', 'json', 'parquet', 'tsv', 'txt']

function triggerUpload() {
  if (!props.disabled) fileInput.value?.click()
}

function onDrop(e) {
  dragover.value = false
  if (props.disabled) return
  const files = Array.from(e.dataTransfer.files)
  processFiles(files)
}

function onFileChange(e) {
  const files = Array.from(e.target.files)
  processFiles(files)
  e.target.value = ''
}

function processFiles(files) {
  const valid = files.filter((f) => {
    const ext = f.name.split('.').pop().toLowerCase()
    if (!allowedExtensions.includes(ext)) {
      ElMessage.warning(`不支持的文件格式: ${f.name}`)
      return false
    }
    if (props.maxSize && f.size > props.maxSize * 1024 * 1024) {
      ElMessage.warning(`文件过大: ${f.name} (限制 ${props.maxSize}MB)`)
      return false
    }
    return true
  })
  if (valid.length) emit('files-selected', valid)
}
</script>

<style scoped>
.file-uploader {
  border: 2px dashed var(--border-color, #d1d5db);
  border-radius: 12px;
  padding: 48px 24px;
  text-align: center;
  cursor: pointer;
  transition: all 0.3s var(--ease-out, cubic-bezier(0.16, 1, 0.3, 1));
  background: var(--bg-card, #fff);
}
.file-uploader:hover,
.file-uploader.is-dragover {
  border-color: var(--color-primary, #22d3ee);
  background: rgba(34, 211, 238, 0.04);
  transform: scale(1.01);
}
.file-uploader.is-disabled {
  opacity: 0.5;
  cursor: not-allowed;
}
.upload-icon { color: var(--color-primary, #22d3ee); margin-bottom: 16px; }
.upload-text .main-text { font-size: 16px; color: var(--text-primary, #1f2937); margin: 0 0 8px; }
.upload-text .main-text em { color: var(--color-primary, #22d3ee); font-style: normal; font-weight: 600; }
.upload-text .sub-text { font-size: 13px; color: var(--text-secondary, #6b7280); margin: 0 0 4px; }
.upload-text .limit-text { font-size: 12px; color: var(--text-tertiary, #9ca3af); margin: 0; }
</style>
