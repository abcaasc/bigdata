import request from './index'

export default {
  // 触发智能分析
  generateInsights(datasetId) {
    return request.post('/insights/generate/', { dataset_id: datasetId })
  },

  // 获取分析结果
  getInsightResult(reportId) {
    return request.get(`/insights/${reportId}/result/`)
  },

  // 获取完整报告
  getReport(reportId) {
    return request.get(`/insights/${reportId}/report/`)
  },

  // 导出报告
  exportReport(reportId, format = 'markdown') {
    return request.get(`/insights/${reportId}/report/export/`, {
      params: { format },
    })
  },

  // 历史报告列表
  getHistory() {
    return request.get('/insights/history/')
  },
}
