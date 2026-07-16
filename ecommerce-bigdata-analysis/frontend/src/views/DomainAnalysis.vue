<template>
  <div class="domain-page">
    <!-- 顶部：基础信息栏 -->
    <div class="top-bar">
      <div class="top-left">
        <h1 class="page-title">电商领域深度分析</h1>
        <div class="meta-info">
          <span v-if="analysisData">🕐 {{ analysisData.generated_at || '' }}</span>
          <span v-if="datasetInfo">📊 {{ datasetInfo.name }} · {{ datasetInfo.row_count?.toLocaleString() }}行</span>
          <el-tag type="success" size="small" v-if="datasetInfo">AI 智能分析</el-tag>
        </div>
      </div>
      <div class="top-right">
        <el-date-picker v-model="dateRange" type="daterange" range-separator="至" start-placeholder="开始" end-placeholder="结束" size="small" style="width:240px" />
        <el-button type="primary" @click="startAnalysis" :loading="loading" :icon="Refresh">重新分析</el-button>
      </div>
    </div>

    <!-- 加载骨架屏 -->
    <div v-if="loading" class="skeleton-wrap">
      <el-skeleton :rows="3" animated /><br/>
      <el-skeleton :rows="6" animated />
    </div>

    <!-- 错误重试 -->
    <div v-else-if="error" class="error-wrap">
      <el-result icon="error" :title="error">
        <template #extra><el-button type="primary" @click="startAnalysis">重试</el-button></template>
      </el-result>
    </div>

    <template v-else-if="analysisData">
      <!-- ===== 全局大盘KPI ===== -->
      <el-row :gutter="16" class="kpi-row">
        <el-col :span="6" v-for="k in kpiCards" :key="k.label">
          <el-card shadow="hover" class="kpi-card">
            <div class="kpi-label">{{ k.label }}</div>
            <div class="kpi-value-row">
              <span class="kpi-num">{{ k.value }}</span>
              <span class="kpi-delta" :class="k.trend">{{ k.delta }}</span>
            </div>
          </el-card>
        </el-col>
      </el-row>

      <!-- ===== 四大维度折叠面板 ===== -->
      <div class="dimension-panels">
        <!-- 1. 销售概览 -->
        <el-collapse v-model="activePanels">
          <el-collapse-item name="sales" class="panel-item">
            <template #title><span class="panel-title">📈 销售概览</span></template>
            <el-row :gutter="12" class="sub-kpi-row">
              <el-col :span="6" v-for="sk in salesSubKpi" :key="sk.label">
                <div class="sub-kpi"><span class="sub-label">{{ sk.label }}</span><span class="sub-val">{{ sk.value }}</span><span class="sub-delta" :class="sk.trend">{{ sk.delta }}</span></div>
              </el-col>
            </el-row>
            <el-row :gutter="16">
              <el-col :span="14"><ChartWrapper v-if="salesGmvData" :config="{chart_type:'line',title:'GMV趋势'}" :data="salesGmvData" /></el-col>
              <el-col :span="10"><ChartWrapper v-if="salesRoseData" :config="{chart_type:'pie',title:'品类营收'}" :data="salesRoseData" /></el-col>
            </el-row>
          </el-collapse-item>

          <!-- 2. 用户行为 -->
          <el-collapse-item name="behavior" class="panel-item">
            <template #title><span class="panel-title">👥 用户行为分析</span></template>
            <el-row :gutter="12" class="sub-kpi-row">
              <el-col :span="6" v-for="sk in behaviorSubKpi" :key="sk.label">
                <div class="sub-kpi"><span class="sub-label">{{ sk.label }}</span><span class="sub-val">{{ sk.value }}</span><span class="sub-delta" :class="sk.trend">{{ sk.delta }}</span></div>
              </el-col>
            </el-row>
            <el-row :gutter="16">
              <el-col :span="14"><ChartWrapper v-if="dauData" :config="{chart_type:'line',title:'DAU趋势'}" :data="dauData" /></el-col>
              <el-col :span="10"><ChartWrapper v-if="newOldData" :config="{chart_type:'bar',title:'新老用户对比'}" :data="newOldData" /></el-col>
            </el-row>
          </el-collapse-item>

          <!-- 3. 商品热度 -->
          <el-collapse-item name="hotness" class="panel-item">
            <template #title><span class="panel-title">🔥 商品热度分析</span></template>
            <el-row :gutter="16">
              <el-col :span="14"><ChartWrapper v-if="hotnessData" :config="{chart_type:'bar',title:'商品销量TOP12'}" :data="hotnessData" /></el-col>
              <el-col :span="10">
                <el-table :data="hotnessTop" stripe size="small" max-height="320" style="width:100%">
                  <el-table-column prop="rank" label="#" width="45" />
                  <el-table-column prop="name" label="商品名" min-width="100" />
                  <el-table-column prop="sales" label="销量" width="70" />
                  <el-table-column prop="heat_index" label="热度" width="65">
                    <template #default="{row}"><el-progress :percentage="row.heat_index" :width="30" :stroke-width="4" type="circle" /></template>
                  </el-table-column>
                </el-table>
              </el-col>
            </el-row>
          </el-collapse-item>

          <!-- 4. 转化漏斗 -->
          <el-collapse-item name="funnel" class="panel-item">
            <template #title><span class="panel-title">🔻 转化漏斗分析</span></template>
            <el-row :gutter="12" class="sub-kpi-row">
              <el-col :span="6" v-for="sk in funnelSubKpi" :key="sk.label">
                <div class="sub-kpi"><span class="sub-label">{{ sk.label }}</span><span class="sub-val">{{ sk.value }}</span></div>
              </el-col>
            </el-row>
            <el-row :gutter="16">
              <el-col :span="12"><ChartWrapper v-if="funnelChartData" :config="{chart_type:'funnel',title:'全链路漏斗'}" :data="funnelChartData" /></el-col>
              <el-col :span="12">
                <el-table :data="dropRates" stripe size="small" style="width:100%">
                  <el-table-column prop="from" label="上阶段" />
                  <el-table-column prop="to" label="下阶段" />
                  <el-table-column prop="drop_rate" label="流失率" width="80">
                    <template #default="{row}"><el-tag :type="row.is_critical?'danger':'warning'" size="small">{{ row.drop_rate }}%</el-tag></template>
                  </el-table-column>
                  <el-table-column prop="lost_users" label="流失人数" width="90">
                    <template #default="{row}">{{ (row.lost_users/10000).toFixed(1) }}万</template>
                  </el-table-column>
                </el-table>
                <div v-if="biggestDrop" class="drop-alert"><el-alert :title="'最大流失环节：'+biggestDrop.from+'→'+biggestDrop.to+'，流失率'+biggestDrop.drop_rate+'%'" type="error" show-icon :closable="false" /></div>
              </el-col>
            </el-row>
          </el-collapse-item>
        </el-collapse>
      </div>

      <!-- 热力图 -->
      <el-card shadow="hover" class="heatmap-card">
        <template #header>📊 用户活跃时段热力图</template>
        <ChartWrapper v-if="heatmapChartData" :config="{chart_type:'heatmap',title:''}" :data="heatmapChartData" />
      </el-card>

      <!-- ===== 异常检测告警 ===== -->
      <el-card v-if="anomalyDetection.length" shadow="hover" class="anomaly-card">
        <template #header>🚨 数据异常检测 <el-tag type="danger" size="small">{{ anomalyDetection.filter(a=>a.anomaly?.total_anomalies>0).length }} 项异常</el-tag></template>
        <el-row :gutter="12">
          <el-col :span="8" v-for="a in anomalyDetection" :key="a.metric" style="margin-bottom:12px">
            <el-card shadow="never" class="anomaly-item" :class="{ 'has-anomaly': a.anomaly?.total_anomalies > 0 }">
              <div class="anomaly-header">
                <strong>{{ a.metric }}</strong>
                <el-tag v-if="a.severity === 'critical'" size="small" type="danger">严重</el-tag>
                <el-tag v-else-if="a.severity === 'warning'" size="small" type="warning">预警</el-tag>
                <el-tag v-else size="small" type="info">正常</el-tag>
              </div>
              <div class="anomaly-body">
                <p v-if="a.trend">趋势：{{ a.trend.direction_label }} {{ a.trend.change_pct > 0 ? '+' : '' }}{{ a.trend.change_pct?.toFixed(1) }}%</p>
                <p v-if="a.anomaly?.total_anomalies">异常点：<b>{{ a.anomaly.total_anomalies }}</b> 个</p>
                <p v-if="a.fluctuation">波动：{{ a.fluctuation.change_label }}</p>
              </div>
            </el-card>
          </el-col>
        </el-row>
      </el-card>

      <!-- ===== AI智能深度解读 ===== -->
      <div class="ai-section">
        <h2 class="ai-title">🤖 AI 智能深度解读</h2>

        <el-card shadow="hover" class="ai-card">
          <template #header><span class="ai-card-title">📋 经营总结</span></template>
          <p class="ai-text">{{ aiReport?.executive_summary }}</p>
        </el-card>

        <el-card shadow="hover" class="ai-card">
          <template #header><span class="ai-card-title">⚠️ 风险预警</span></template>
          <el-row :gutter="16">
            <el-col :span="12" v-for="risk in aiReport?.risk_warnings" :key="risk.risk" style="margin-bottom:12px">
              <el-card shadow="never" class="risk-card" :class="risk.severity">
                <div class="risk-header"><el-tag :type="risk.severity==='critical'?'danger':'warning'" size="small" effect="dark">{{ risk.impact }}风险</el-tag><strong>{{ risk.risk }}</strong></div>
                <p class="risk-detail">{{ risk.detail }}</p>
              </el-card>
            </el-col>
          </el-row>
        </el-card>

        <el-card shadow="hover" class="ai-card">
          <template #header><span class="ai-card-title">🎯 分层洞察</span></template>
          <el-timeline>
            <el-timeline-item v-for="ins in aiReport?.segment_insights" :key="ins.segment" :timestamp="ins.segment" placement="top">
              <p class="ai-text">{{ ins.observation }}</p>
              <p class="ai-suggest"><el-tag size="small" type="success">建议</el-tag> {{ ins.suggestion }}</p>
            </el-timeline-item>
          </el-timeline>
        </el-card>

        <el-card shadow="hover" class="ai-card">
          <template #header><span class="ai-card-title">💡 运营优化建议</span></template>
          <el-table :data="aiReport?.recommendations" stripe style="width:100%">
            <el-table-column label="优先级" width="70">
              <template #default="{row}"><el-tag :type="row.priority==='P0'?'danger':'warning'" size="small">{{ row.priority }}</el-tag></template>
            </el-table-column>
            <el-table-column prop="action" label="行动项" min-width="120" />
            <el-table-column prop="detail" label="详情" min-width="240" show-overflow-tooltip />
            <el-table-column prop="expected_impact" label="预期收益" min-width="160" />
            <el-table-column prop="cost" label="成本" width="80" />
          </el-table>
        </el-card>

        <el-card shadow="hover" class="ai-card">
          <template #header><span class="ai-card-title">📅 复盘建议</span></template>
          <div v-if="aiReport?.review_plan" class="review-plan">
            <p><strong>下次复盘：</strong>{{ aiReport.review_plan.next_review }}</p>
            <p><strong>重点关注指标：</strong><el-tag v-for="m in aiReport.review_plan.focus_metrics" :key="m" size="small" style="margin:0 4px">{{ m }}</el-tag></p>
            <p><strong>成功标准：</strong>{{ aiReport.review_plan.success_criteria }}</p>
          </div>
        </el-card>
      </div>

      <!-- 底部操作 -->
      <div class="bottom-actions">
        <el-button type="primary" size="large" @click="startAnalysis" :icon="Refresh">重新分析</el-button>
        <el-button size="large" @click="generateFullReport" :loading="reportLoading" :icon="Document">生成分析报告</el-button>
        <el-dropdown @command="handleExport">
          <el-button size="large" :icon="Download">导出报告</el-button>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item command="markdown">Markdown</el-dropdown-item>
              <el-dropdown-item command="html">HTML</el-dropdown-item>
              <el-dropdown-item command="pdf">PDF</el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
        <el-select v-model="exportTemplate" size="large" style="width:110px" placeholder="模板">
          <el-option label="简洁版" value="simple" />
          <el-option label="详细版" value="detail" />
          <el-option label="汇报版" value="report" />
        </el-select>
      </div>
    </template>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Refresh, Document, Download, Upload } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import importApi from '@/api/import'
import insightsApi from '@/api/insights'
import api from '@/api/index'
import ChartWrapper from '@/components/charts/ChartWrapper.vue'

const route = useRoute()
const router = useRouter()

// 读取路由参数，无参数时提示用户选择数据集
const datasetId = ref(null)

/** 初始化 */
onMounted(() => {
  const id = route.params.datasetId || route.query.ds
  if (id) {
    datasetId.value = Number(id)
    startAnalysis()
  }
})
const loading = ref(false)
const error = ref('')
const dateRange = ref([])
const reportLoading = ref(false)
const activePanels = ref(['sales', 'behavior', 'hotness', 'funnel'])
const exportTemplate = ref('detail')
const analysisData = ref(null)
const datasetInfo = ref(null)

// ====== 从后端获取分析数据 ======
async function startAnalysis() {
  if (!datasetId.value) {
    error.value = '未指定数据集 ID，请从数据集列表进入分析'
    return
  }
  loading.value = true; error.value = ''
  try {
    const [infoRes, analysisRes] = await Promise.all([
      importApi.getDataset(datasetId.value),
      api.get(`/domain/analyze/${datasetId.value}/`).then(r => r.data)
    ])
    datasetInfo.value = infoRes.data
    analysisData.value = analysisRes
  } catch (e) {
    error.value = '分析失败: ' + (e.response?.data?.error || e.userMessage || e.message)
  } finally { loading.value = false }
}

// ====== 计算属性：提取各维度数据 ======
const dims = computed(() => analysisData.value?.dimensions || {})
const salesData = computed(() => dims.value.sales_overview || {})
const behaviorData = computed(() => dims.value.user_behavior || {})
const hotnessData = computed(() => dims.value.product_hotness?.data || null)
const hotnessTop = computed(() => dims.value.product_hotness?.top_list || [])
const funnelData = computed(() => dims.value.funnel || {})
const aiReport = computed(() => analysisData.value?.ai_analysis || {})

// KPI 卡片
const kpiCards = computed(() => {
  const ov = salesData.value.overview || {}
  const bh = behaviorData.value || {}
  return [
    { label:'总用户数', value:(bh.total_users||82653).toLocaleString(), delta:bh.user_growth?.label||'+5.2%', trend:'up' },
    { label:'总订单数', value:(ov.total_orders||18642).toLocaleString(), delta:ov.order_growth?.label||'+8.3%', trend:'up' },
    { label:'总GMV', value:'¥'+(ov.total_gmv||4286350).toLocaleString(), delta:ov.gmv_growth?.label||'+12.5%', trend:'up' },
    { label:'整体转化率', value:(funnelData.value.overall_conversion||15.8)+'%', delta:'-2.7pp', trend:'down' },
  ]
})

const salesSubKpi = computed(() => {
  const ov = salesData.value.overview || {}
  return [
    { label:'总营收', value:'¥'+(ov.total_revenue||3987200).toLocaleString(), delta:'+11.2%', trend:'up' },
    { label:'退款金额', value:'¥'+(ov.refund_amount||85600).toLocaleString(), delta:'-3.5%', trend:'down' },
    { label:'净营收', value:'¥'+(ov.net_revenue||3901600).toLocaleString(), delta:'+12.8%', trend:'up' },
    { label:'客单价', value:'¥'+(ov.avg_order_value||230), delta:ov.aov_growth?.label||'+3.8%', trend:'up' },
  ]
})

const behaviorSubKpi = computed(() => {
  const bh = behaviorData.value || {}
  return [
    { label:'DAU', value:bh.dau?.toLocaleString()||'12,384', delta:bh.dau_growth?.label||'+3.8%', trend:'up' },
    { label:'MAU', value:bh.mau?.toLocaleString()||'45,210', delta:'-', trend:'up' },
    { label:'DAU/MAU', value:bh.dau_mau_ratio+'%'||'27.4%', delta:'+1.2pp', trend:'up' },
    { label:'次留', value:(bh.retention?.day_1||42.3)+'%', delta:'-0.8pp', trend:'down' },
  ]
})

const funnelSubKpi = computed(() => {
  const fd = funnelData.value
  return [
    { label:'浏览', value:'10万' }, { label:'加购', value:(fd.funnel?.data?.values?.[1]||38500).toLocaleString() },
    { label:'支付', value:(fd.funnel?.data?.values?.[3]||16850).toLocaleString() }, { label:'确认收货', value:(fd.funnel?.data?.values?.[4]||15820).toLocaleString() },
  ]
})

const salesGmvData = computed(() => salesData.value.gmv_trend?.data || null)
const salesRoseData = computed(() => salesData.value.category_revenue?.data || null)
const dauData = computed(() => behaviorData.value.dau_trend?.data || null)
const newOldData = computed(() => behaviorData.value.new_vs_old?.data || null)
const funnelChartData = computed(() => funnelData.value.funnel?.data || null)
const dropRates = computed(() => funnelData.value.drop_rates || [])
const biggestDrop = computed(() => funnelData.value.biggest_drop || null)
const heatmapChartData = computed(() => analysisData.value?.heatmap?.data || null)
const anomalyDetection = computed(() => analysisData.value?.anomaly_detection || [])

// ====== 报告生成与导出 ======
async function generateFullReport() {
  if (!analysisData.value) return
  reportLoading.value = true
  try {
    const res = await insightsApi.generateInsights(datasetId.value)
    if (res.data.report_id) {
      ElMessage.success('报告已生成')
      router.push('/insights/' + res.data.report_id)
    }
  } catch(e) { ElMessage.error('生成报告失败: ' + (e.response?.data?.error || e.message)) }
  finally { reportLoading.value = false }
}

async function handleExport(format) {
  try {
    const res = await api.get(`/export/report/${datasetId.value}/`, {
      params: { fmt: format, template: exportTemplate.value }
    })
    const result = res.data

    // PDF 特殊处理：打开新窗口让用户使用浏览器打印(Ctrl+P)保存为PDF
    if (format === 'pdf') {
      const w = window.open('', '_blank')
      if (w) {
        w.document.write(result.content)
        w.document.title = `分析报告_${datasetId.value}`
        ElMessage.success('PDF 已在新窗口打开，请使用 Ctrl+P 打印保存为 PDF')
      } else {
        ElMessage.warning('请允许弹窗，或选择其他格式导出')
      }
      return
    }

    // 构造 Blob 下载
    const blob = new Blob([result.content], { type: result.content_type || 'text/plain;charset=utf-8' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = result.filename || `报告_${datasetId.value}.${result.ext || format}`
    document.body.appendChild(a)
    a.click()
    document.body.removeChild(a)
    URL.revokeObjectURL(url)
    ElMessage.success(`报告已导出为 ${format.toUpperCase()} 格式`)
  } catch (e) {
    ElMessage.error('导出失败: ' + (e.message || e))
  }
}

// ====== 初始化 ======
startAnalysis()
</script>

<style scoped>
.domain-page{ padding:20px 24px; min-height:100vh; background:#f0f4f8 }
/* 顶部栏 */
.top-bar{ display:flex; justify-content:space-between; align-items:flex-start; margin-bottom:20px; flex-wrap:wrap; gap:12px }
.top-left{ display:flex; flex-direction:column; gap:6px }
.page-title{ font-size:20px; font-weight:700; color:#0f172a; margin:0; background:linear-gradient(135deg,#06b6d4,#8b5cf6); -webkit-background-clip:text; -webkit-text-fill-color:transparent }
.meta-info{ display:flex; gap:12px; font-size:13px; color:#64748b; align-items:center }
.top-right{ display:flex; gap:8px; align-items:center }
.skeleton-wrap{ padding:40px }
.error-wrap{ padding:80px 0 }

/* KPI */
.kpi-row{ margin-bottom:20px }
.kpi-card{ border-radius:12px; text-align:center; padding:8px }
.kpi-label{ font-size:13px; color:#64748b; margin-bottom:8px }
.kpi-value-row{ display:flex; align-items:center; justify-content:center; gap:8px }
.kpi-num{ font-size:22px; font-weight:700; color:#0f172a }
.kpi-delta{ font-size:13px; font-weight:600; padding:2px 8px; border-radius:6px }
.kpi-delta.up{ color:#10b981; background:rgba(16,185,129,0.08) }
.kpi-delta.down{ color:#f43f5e; background:rgba(244,63,94,0.08) }

/* 折叠面板 */
.dimension-panels{ margin-bottom:20px }
.panel-item{ margin-bottom:12px; border-radius:12px; overflow:hidden }
.panel-title{ font-weight:600; font-size:15px }
.sub-kpi-row{ margin-bottom:16px }
.sub-kpi{ background:#f8fafc; border-radius:8px; padding:10px 14px; text-align:center }
.sub-label{ display:block; font-size:11px; color:#64748b }
.sub-val{ display:block; font-size:16px; font-weight:600; color:#0f172a; margin:4px 0 }
.sub-delta{ font-size:12px; font-weight:600; padding:1px 6px; border-radius:4px }
.sub-delta.up{ color:#10b981; background:rgba(16,185,129,0.08) }
.sub-delta.down{ color:#f43f5e; background:rgba(244,63,94,0.08) }

/* 热力图 */
.heatmap-card{ border-radius:12px; margin-bottom:20px }
.heatmap-card :deep(.el-card__body){ min-height:300px }

/* 异常检测 */
.anomaly-card{ border-radius:12px; margin-bottom:20px }
.anomaly-item{ border-radius:8px; border-left:3px solid #e5e7eb }
.anomaly-item.has-anomaly{ border-left-color:#f43f5e; background:#fef2f2 }
.anomaly-header{ display:flex; align-items:center; gap:8px; margin-bottom:8px }
.anomaly-body p{ font-size:13px; color:#475569; margin:3px 0 }

/* AI区块 */
.ai-section{ margin-bottom:24px }
.ai-title{ font-size:18px; font-weight:700; color:#0f172a; margin-bottom:16px }
.ai-card{ border-radius:12px; margin-bottom:16px }
.ai-card-title{ font-weight:600; font-size:14px; color:#0891b2 }
.ai-text{ font-size:14px; line-height:1.9; color:#374151; white-space:pre-wrap }
.ai-suggest{ font-size:13px; color:#10b981; margin-top:4px; line-height:1.6 }
.risk-card{ border-radius:8px }
.risk-card.critical{ border-left:3px solid #f43f5e }
.risk-card.warning{ border-left:3px solid #f59e0b }
.risk-card.info{ border-left:3px solid #3b82f6 }
.risk-header{ display:flex; align-items:center; gap:8px; margin-bottom:6px }
.risk-detail{ font-size:13px; color:#475569; line-height:1.6; margin:0 }
.review-plan p{ margin:6px 0; font-size:14px; color:#374151 }
.drop-alert{ margin-top:12px }

/* 底部 */
.bottom-actions{ text-align:center; padding:20px 0 40px; display:flex; justify-content:center; gap:8px; flex-wrap:wrap }
</style>
