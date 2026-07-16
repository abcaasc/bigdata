import request from './index'

export default {
  /** 获取数据集的大屏配置 */
  getConfig(datasetId) {
    return request.get(`/dashboard/config/${datasetId}/`)
  },

  /** 获取单个图表数据 */
  getChartData(datasetId, chartId) {
    return request.get(`/dashboard/chart-data/${datasetId}/${chartId}/`)
  },
}
