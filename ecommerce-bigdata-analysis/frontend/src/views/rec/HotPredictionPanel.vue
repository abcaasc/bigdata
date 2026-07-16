<template>
  <div class="hot-panel">
    <!-- 参数 -->
    <div class="param-bar">
      <div class="param-item">
        <span class="param-label">预测周期(天)</span>
        <el-input-number v-model="forecastDays" :min="7" :max="60" :step="7" size="small" style="width: 120px" />
      </div>
      <el-button type="danger" size="small" @click="loadPrediction" :loading="loading" icon="TrendCharts">开始预测</el-button>
      <el-button size="small" @click="showHelp = !showHelp" text>使用说明</el-button>
    </div>

    <el-alert v-if="showHelp" type="info" show-icon :closable="false" class="help-alert">
      <template #title>
        <p>Holt-Winters 指数平滑预测模型：基于历史销量数据预测未来趋势，综合销量、增速、评论多维度评分。</p>
        <p>• <b>🔥 爆款</b>（评分≥80）：建议加大库存与推广</p>
        <p>• <b>潜力款</b>（60-79）：建议配合促销活动</p>
        <p>• <b>稳定款</b>（40-59）：建议优化商品展示</p>
        <p>• <b>低效款</b>（<40）：建议评估上架必要性</p>
        <p>• <b>MAPE</b>：平均绝对百分比误差，越小越准确</p>
      </template>
    </el-alert>

    <!-- 错误 -->
    <el-result v-if="error" icon="error" :title="error" />

    <!-- 摘要 -->
    <el-row v-if="result" :gutter="16" class="summary-row">
      <el-col :span="6">
        <el-card shadow="hover" class="summary-card">
          <div class="card-value">{{ result.total_products }}</div>
          <div class="card-label">参与分析商品数</div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="summary-card">
          <div class="card-value">{{ (result.aggregate?.total_sales || 0).toLocaleString() }}</div>
          <div class="card-label">历史总销量</div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="summary-card">
          <div class="card-value">{{ result.forecast_days }}天</div>
          <div class="card-label">预测周期</div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="summary-card" :class="{ 'mape-poor': result.mape_level === 'poor', 'mape-fair': result.mape_level === 'fair' }">
          <div class="card-value">{{ result.model_mape || '-' }}%</div>
          <div class="card-label">
            模型 MAPE
            <el-tag v-if="result.mape_level === 'poor'" type="danger" size="small" style="margin-left:4px">{{ result.mape_label }}</el-tag>
            <el-tag v-else-if="result.mape_level === 'fair'" type="warning" size="small" style="margin-left:4px">{{ result.mape_label }}</el-tag>
            <el-tag v-else-if="result.mape_level === 'good'" type="success" size="small" style="margin-left:4px">{{ result.mape_label }}</el-tag>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- MAPE 高预警 -->
    <el-alert
      v-if="result && result.model_mape > 50"
      :type="result.model_mape > 100 ? 'error' : 'warning'"
      show-icon
      :closable="false"
      class="mape-warning"
    >
      <template #title>
        ⚠️ 预测模型精度较低（MAPE={{ result.model_mape }}%），预测值仅供参考趋势方向，不建议用于精确决策。
        可能原因：数据波动剧烈、缺少时间维度、或数据集不适合时序建模。
      </template>
    </el-alert>

    <!-- 数据诊断信息 -->
    <el-alert v-if="result?.data_diagnosis" type="info" show-icon :closable="false" class="data-diagnosis">
      <template #title>
        <span style="font-size:12px">
          字段匹配：商品「{{ result.data_diagnosis.matched_columns.product }}」|
          销量「{{ result.data_diagnosis.matched_columns.sales }}」|
          价格「{{ result.data_diagnosis.matched_columns.price }}」|
          评论「{{ result.data_diagnosis.matched_columns.comment }}」|
          日期「{{ result.data_diagnosis.matched_columns.date }}」
        </span>
      </template>
    </el-alert>

    <!-- 销量预测曲线（有日期数据时） -->
    <el-card v-if="result?.daily_series" shadow="never" class="section-card">
      <template #header>
        <span>📈 日销量趋势与预测</span>
      </template>
      <div ref="trendChartRef" style="width: 100%; height: 300px"></div>
    </el-card>

    <!-- 预测销量（始终显示，只要有预测结果） -->
    <el-card v-if="result?.predicted_total_sales?.length" shadow="never" class="section-card">
      <template #header>
        <span>📊 未来 {{ result.forecast_days }} 天销量预测</span>
      </template>
      <div ref="forecastChartRef" style="width: 100%; height: 250px"></div>
    </el-card>

    <!-- 爆款排列表 -->
    <el-card v-if="result?.predictions?.length" shadow="never" class="section-card">
      <template #header>
        <span>🏆 单品爆款潜力排名</span>
      </template>
      <el-table :data="result.predictions" size="small" border stripe max-height="500">
        <el-table-column label="排名" width="60" type="index" />
        <el-table-column label="商品名称" min-width="180" prop="product_name" />
        <el-table-column label="店铺" width="120" prop="shop" />
        <el-table-column label="销量" width="100" prop="sales">
          <template #default="{ row }">{{ row.sales?.toLocaleString() }}</template>
        </el-table-column>
        <el-table-column label="价格" width="100" prop="price">
          <template #default="{ row }">¥{{ row.price?.toFixed(2) }}</template>
        </el-table-column>
        <el-table-column label="评论数" width="80" prop="comments" />
        <el-table-column label="爆款评分" width="110">
          <template #default="{ row }">
            <el-progress
              :percentage="row.hot_score"
              :color="row.hot_score >= 80 ? '#f43f5e' : row.hot_score >= 60 ? '#f97316' : row.hot_score >= 40 ? '#3b82f6' : '#94a3b8'"
              :stroke-width="12"
              :text-inside="true"
              :format="() => row.hot_score"
            />
          </template>
        </el-table-column>
        <el-table-column label="潜力标签" width="110">
          <template #default="{ row }">
            <el-tag
              :type="row.potential_label?.includes('爆款') ? 'danger' : row.potential_label?.includes('潜力') ? 'warning' : 'info'"
              size="small"
            >{{ row.potential_label }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="成长率" width="90">
          <template #default="{ row }">{{ row.growth_rate }}%</template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 推荐说明 -->
    <el-alert v-if="result?.summary" :title="result.summary" type="success" show-icon :closable="false" class="summary-alert" />

    <el-empty v-if="!loading && !result && !error" description="点击「开始预测」进行爆款分析" />
  </div>
</template>

<script setup>
import { ref, watch, nextTick } from 'vue'
import recommendApi from '@/api/recommend'

const props = defineProps({ datasetId: { type: [Number, String], required: true } })

const loading = ref(false)
const error = ref('')
const result = ref(null)
const forecastDays = ref(14)
const showHelp = ref(false)
const trendChartRef = ref(null)
const forecastChartRef = ref(null)

watch(() => props.datasetId, () => { result.value = null; error.value = '' })

async function loadPrediction() {
  if (!props.datasetId) return
  loading.value = true; error.value = ''; result.value = null
  try {
    const res = await recommendApi.getHotPrediction(props.datasetId, forecastDays.value)
    if (res.data.error) {
      error.value = res.data.error
    } else {
      result.value = res.data
      await nextTick()
      renderCharts()
    }
  } catch (e) {
    error.value = '请求失败: ' + (e.response?.data?.error || e.message)
  }
  loading.value = false
}

function renderCharts() {
  renderTrendChart()
  renderForecastChart()
}

function renderTrendChart() {
  if (!trendChartRef.value || !result.value?.daily_series) return
  const echarts = window.echarts
  if (!echarts) return
  const chart = echarts.init(trendChartRef.value)
  const ds = result.value.daily_series
  chart.setOption({
    title: { text: '日销量趋势', left: 'center', textStyle: { fontSize: 14 } },
    tooltip: { trigger: 'axis' },
    xAxis: { type: 'category', data: ds.dates, axisLabel: { rotate: 45, fontSize: 10 } },
    yAxis: { type: 'value', name: '销量' },
    series: [
      { name: '历史销量', type: 'line', data: ds.values, smooth: true, areaStyle: { opacity: 0.3 }, itemStyle: { color: '#3b82f6' } },
      { name: '预测销量', type: 'line', data: [...ds.values, ...result.value.predicted_total_sales], smooth: true, lineStyle: { type: 'dashed', color: '#f43f5e' }, itemStyle: { color: '#f43f5e' } },
    ],
  })
  window.addEventListener('resize', () => chart.resize())
}

function renderForecastChart() {
  if (!forecastChartRef.value || !result.value?.predicted_total_sales?.length) return
  const echarts = window.echarts
  if (!echarts) return
  const chart = echarts.init(forecastChartRef.value)
  const pred = result.value.predicted_total_sales
  chart.setOption({
    title: { text: `未来 ${pred.length} 天预测走势`, left: 'center', textStyle: { fontSize: 14 } },
    tooltip: { trigger: 'axis' },
    xAxis: { type: 'category', data: pred.map((_, i) => `第${i + 1}天`) },
    yAxis: { type: 'value', name: '预测销量' },
    series: [
      { name: '预测销量', type: 'bar', data: pred, itemStyle: { color: '#f43f5e', borderRadius: [4, 4, 0, 0] }, label: { show: true, position: 'top', fontSize: 10 } },
    ],
  })
  window.addEventListener('resize', () => chart.resize())
}
</script>

<style scoped>
.param-bar {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
  margin-bottom: 16px;
}
.param-item {
  display: flex;
  align-items: center;
  gap: 4px;
}
.param-label {
  font-size: 12px;
  color: #475569;
  white-space: nowrap;
}
.help-alert { margin-bottom: 16px; }
.mape-warning { margin-bottom: 16px; }
.data-diagnosis { margin-bottom: 16px; }
.data-diagnosis :deep(.el-alert__title) { white-space: normal; line-height: 1.5; }
.summary-row { margin-bottom: 16px; }
.summary-card { text-align: center; transition: border-color 0.3s; }
.card-value { font-size: 24px; font-weight: 700; color: #0f172a; }
.card-label { font-size: 12px; color: #64748b; margin-top: 4px; display: flex; align-items: center; justify-content: center; flex-wrap: wrap; gap: 2px; }
.mape-poor { border-color: #f43f5e; --el-card-border-color: #f43f5e; }
.mape-fair { border-color: #f97316; --el-card-border-color: #f97316; }
.section-card { margin-bottom: 16px; }
.summary-alert { margin-top: 16px; }
</style>
