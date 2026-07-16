/**
 * 动态数据驱动大屏 — API 模块
 * 提供数据集管理、大屏配置、图表数据、报告生成等接口调用
 */
import request from './index'

export default {
  /**
   * 获取数据集列表
   * @returns {Promise} 数据集数组 [{ id, name, domain, row_count, status, ... }]
   */
  fetchDatasets() {
    return request.get('/datasets/')
  },

  /**
   * 获取单个数据集详情
   * @param {number} id - 数据集ID
   * @returns {Promise} 数据集完整信息
   */
  fetchDatasetDetail(id) {
    return request.get(`/datasets/${id}/`)
  },

  /**
   * 上传数据集文件
   * @param {FormData} formData - 包含 file 字段的表单数据
   * @returns {Promise} 上传结果 { task_id, dataset_id, ... }
   */
  uploadDataset(formData) {
    // 注意：不要手动设置 Content-Type！Axios 检测到 FormData 会自动设置（含 boundary）
    return request.post('/import/upload/', formData)
  },

  /**
   * 获取指定数据集的大屏配置
   * 返回仪表盘的图表布局、类型、尺寸等定义
   * @param {number} datasetId - 数据集ID
   * @returns {Promise} DashboardConfig { id, name, charts: [...] }
   */
  getDashboardConfig(datasetId) {
    return request.get(`/dashboard/config/${datasetId}/`)
  },

  /**
   * 获取指定数据集下某个图表的具体数据
   * @param {number} datasetId - 数据集ID
   * @param {string} chartId - 图表标识ID
   * @returns {Promise} 图表渲染所需的数据
   */
  getChartData(datasetId, chartId) {
    return request.get(`/dashboard/chart-data/${datasetId}/${chartId}/`)
  },

  /**
   * 触发对指定数据集的 AI 分析，生成分析报告
   * @param {number} datasetId - 数据集ID
   * @returns {Promise} { report_id, status }
   */
  generateReport(datasetId) {
    return request.post('/insights/generate/', { dataset_id: datasetId })
  },

  /**
   * 获取已生成的分析报告内容
   * @param {number} datasetId - 数据集ID
   * @returns {Promise} 报告完整数据 { title, findings, recommendations, ... }
   */
  getReport(datasetId) {
    return request.get(`/insights/report/${datasetId}/`)
  },

  /**
   * 导出分析报告（PDF / Word 格式）
   * @param {number} datasetId - 数据集ID
   * @param {string} format - 导出格式: 'pdf' | 'word'
   * @returns {Promise} 文件下载内容
   */
  exportReport(datasetId, format) {
    return request.get(`/export/report/${datasetId}/`, {
      params: { fmt: format },
    })
  },

  /**
   * 导出数据集原始数据（Excel / CSV 格式）
   * @param {number} datasetId - 数据集ID
   * @param {string} format - 导出格式: 'excel' | 'csv'
   * @returns {Promise} 文件下载内容
   */
  exportData(datasetId, format) {
    return request.get(`/export/data/${datasetId}/`, {
      params: { fmt: format },
    })
  },
}
