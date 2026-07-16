import request from './index'

export default {
  /** 导出分析报告 */
  exportReport(datasetId, format = 'markdown') {
    return request.get(`/export/report/${datasetId}/`, { params: { fmt: format } })
  },

  /** 导出数据报表 */
  exportData(datasetId, format = 'xlsx') {
    return request.get(`/export/data/${datasetId}/`, { params: { fmt: format } })
  },
}
