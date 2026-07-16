import request from './index'

export default {
  // 文件上传（普通模式）
  uploadFile(file, name) {
    const formData = new FormData()
    formData.append('file', file)
    if (name) formData.append('name', name)
    return request.post('/import/upload/', formData)
  },

  // 大数据模式上传（>=1GB -> HDFS + PySpark，带预览）
  bigdataUpload(file, name) {
    const formData = new FormData()
    formData.append('file', file)
    if (name) formData.append('name', name)
    return request.post('/import/bigdata/upload/', formData, {
      timeout: 600000,
    })
  },

  // 启动大数据分析流水线（预览确认后调用）
  bigdataStartPipeline(taskId) {
    return request.post('/import/bigdata/start/', { task_id: taskId })
  },

  // 大数据任务状态轮询
  bigdataTaskStatus(taskId) {
    return request.get(`/import/bigdata/task/${taskId}/status/`)
  },

  // ML 深度数据分析
  mlAnalyze(datasetId) {
    return request.get(`/ml/analyze/?dataset_id=${datasetId}`)
  },

  // 多数据集交叉关联分析
  crossAnalyze(datasetIds) {
    return request.post('/datasets/cross-analyze/', { dataset_ids: datasetIds })
  },

  // 数据预览
  previewData(taskId) {
    return request.post('/import/preview/', { task_id: taskId })
  },

  // 字段检测
  detectFields(taskId) {
    return request.post('/import/detect-fields/', { task_id: taskId })
  },

  // 领域识别
  classifyDomain(taskId) {
    return request.post('/import/classify-domain/', { task_id: taskId })
  },

  // 确认导入
  confirmImport(taskId, domain, fieldMappings) {
    return request.post('/import/confirm/', {
      task_id: taskId,
      domain: domain,
      field_mappings: fieldMappings,
    })
  },

  // 任务状态
  getTaskStatus(taskId) {
    return request.get(`/import/task/${taskId}/status/`)
  },

  // 任务报告
  getTaskReport(taskId) {
    return request.get(`/import/task/${taskId}/report/`)
  },

  // 数据集列表
  getDatasets(params) {
    return request.get('/datasets/', { params })
  },

  // 数据集详情
  getDataset(id) {
    return request.get(`/datasets/${id}/`)
  },

  // 删除数据集
  deleteDataset(id) {
    return request.delete(`/datasets/${id}/`)
  },

  // 数据集抽样
  getDatasetSample(id, rows = 50) {
    return request.get(`/datasets/${id}/sample/`, { params: { rows } })
  },
}
