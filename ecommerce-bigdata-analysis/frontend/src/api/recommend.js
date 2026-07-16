import request from './index'

export default {
  // 商品关联规则挖掘
  getAssociationRules(datasetId, params = {}) {
    return request.get('/recommend/rules/', {
      params: { dataset_id: datasetId, ...params },
    })
  },

  // 单品爆款预测
  getHotPrediction(datasetId, days = 14) {
    return request.get('/recommend/hot-predict/', {
      params: { dataset_id: datasetId, days },
    })
  },
}
