<template>
  <div class="rules-panel">
    <!-- 参数配置 -->
    <div class="param-bar">
      <div class="param-item">
        <span class="param-label">最小支持度</span>
        <el-input-number v-model="minSupport" :min="0.01" :max="0.5" :step="0.01" :precision="2" size="small" style="width: 120px" />
      </div>
      <div class="param-item">
        <span class="param-label">最小置信度</span>
        <el-input-number v-model="minConfidence" :min="0.1" :max="0.9" :step="0.05" :precision="2" size="small" style="width: 120px" />
      </div>
      <div class="param-item">
        <span class="param-label">最小提升度</span>
        <el-input-number v-model="minLift" :min="1.0" :max="10" :step="0.1" :precision="1" size="small" style="width: 120px" />
      </div>
      <el-button type="primary" size="small" @click="loadRules" :loading="loading" icon="Search">挖掘规则</el-button>
      <el-button size="small" @click="showHelp = !showHelp" text>使用说明</el-button>
    </div>

    <!-- 使用说明 -->
    <el-alert v-if="showHelp" type="info" show-icon :closable="false" class="help-alert">
      <template #title>
        <p>FP-Growth 关联规则挖掘：系统自动将数据集中的商品按店铺/品类分组构建购物篮，挖掘商品间的「买了还买」关系。</p>
        <p>• <b>支持度</b>：规则覆盖的交易比例，值越高规则越普遍</p>
        <p>• <b>置信度</b>：买 A 后买 B 的条件概率，值越高关联越确定</p>
        <p>• <b>提升度</b>：>1 表示正向关联，值越大关联越强，建议优先关注提升度 > 3 的规则</p>
      </template>
    </el-alert>

    <!-- 错误 -->
    <el-result v-if="error" icon="error" :title="error" />

    <!-- 摘要卡片 -->
    <el-row v-if="result" :gutter="16" class="summary-row">
      <el-col :span="6">
        <el-card shadow="hover" class="summary-card">
          <div class="card-value">{{ result.total_baskets }}</div>
          <div class="card-label">购物篮数</div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="summary-card">
          <div class="card-value">{{ result.total_rules }}</div>
          <div class="card-label">关联规则数</div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="summary-card">
          <div class="card-value">{{ result.rules?.[0]?.lift || '-' }}</div>
          <div class="card-label">最高提升度</div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="summary-card">
          <div class="card-value">{{ (result.rules?.filter(r => r.lift > 3)?.length || 0) }}</div>
          <div class="card-label">高价值规则(提升度>3)</div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 阈值自动降级提示 -->
    <el-alert
      v-if="result?.threshold_used?.auto_adjusted"
      type="warning"
      show-icon
      :closable="false"
      class="threshold-alert"
    >
      <template #title>
        系统已自动降低阈值以挖掘规则（支持度: {{ result.threshold_used.min_support }}，
        置信度: {{ result.threshold_used.min_confidence }}，提升度: {{ result.threshold_used.min_lift }}）。
        如需更严格的规则，请手动调高参数后重试。
      </template>
    </el-alert>

    <!-- 无规则时的友好提示 -->
    <el-card v-if="result && !result.rules?.length" shadow="never" class="section-card">
      <template #header>
        <span>📊 分析结果</span>
      </template>
      <el-empty description="未挖掘到满足条件的关联规则">
        <template #image>
          <el-icon :size="60" color="#94a3b8"><Search /></el-icon>
        </template>
      </el-empty>
      <div class="no-rules-tips" v-if="result.message || result.basket_key">
        <p v-if="result.basket_key" class="tip-item">
          <b>分篮策略：</b>{{ result.basket_key }}
        </p>
        <p v-if="result.message" class="tip-item">{{ result.message }}</p>
        <el-divider />
        <p class="tip-suggest"><b>建议：</b></p>
        <ul class="suggest-list">
          <li>尝试降低「最小支持度」（如 0.005）和「最小置信度」（如 0.2）</li>
          <li>降低「最小提升度」至 1.0 以查看更多弱关联</li>
          <li>当前数据集可能缺少用户ID/订单号等天然分组字段，导致购物篮构建粒度过粗</li>
        </ul>
      </div>
    </el-card>

    <!-- 关联规则表 -->
    <el-card v-if="result?.rules?.length" shadow="never" class="section-card">
      <template #header>
        <span>📋 商品关联规则列表</span>
      </template>
      <el-table :data="result.rules" size="small" border stripe max-height="500">
        <el-table-column label="组合商品 (前项)" min-width="180">
          <template #default="{ row }">{{ row.antecedent.join(' + ') }}</template>
        </el-table-column>
        <el-table-column label="推荐商品 (后项)" min-width="150" prop="consequent">
          <template #default="{ row }">{{ row.consequent.join('、') }}</template>
        </el-table-column>
        <el-table-column label="支持度" width="100" prop="support">
          <template #default="{ row }">{{ (row.support * 100).toFixed(2) }}%</template>
        </el-table-column>
        <el-table-column label="置信度" width="100" prop="confidence">
          <template #default="{ row }">{{ (row.confidence * 100).toFixed(1) }}%</template>
        </el-table-column>
        <el-table-column label="提升度" width="90" prop="lift">
          <template #default="{ row }">
            <el-tag :type="row.lift > 3 ? 'danger' : row.lift > 2 ? 'warning' : 'info'" size="small">
              {{ row.lift.toFixed(2) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="关联强度" width="100">
          <template #default="{ row }">
            <el-tag :type="row.lift > 3 ? 'danger' : row.lift > 2 ? 'warning' : 'info'" size="small" effect="plain">
              {{ row.lift > 3 ? '⭐强关联' : row.lift > 2 ? '中关联' : '弱关联' }}
            </el-tag>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 商品关联网络 -->
    <el-card v-if="result?.network?.nodes?.length" shadow="never" class="section-card">
      <template #header>
        <span>🔗 商品关联网络图</span>
      </template>
      <div ref="networkRef" style="width: 100%; height: 400px"></div>
    </el-card>

    <!-- 摘要说明 -->
    <el-alert v-if="result?.summary" :title="result.summary" type="success" show-icon :closable="false" class="summary-alert" />

    <!-- 空状态 -->
    <el-empty v-if="!loading && !result && !error" description="点击「挖掘规则」开始分析" />
  </div>
</template>

<script setup>
import { ref, watch, nextTick } from 'vue'
import { Search } from '@element-plus/icons-vue'
import recommendApi from '@/api/recommend'

const props = defineProps({ datasetId: { type: [Number, String], required: true } })

const loading = ref(false)
const error = ref('')
const result = ref(null)
const minSupport = ref(0.02)
const minConfidence = ref(0.4)
const minLift = ref(1.2)
const showHelp = ref(false)
const networkRef = ref(null)

watch(() => props.datasetId, () => { result.value = null; error.value = '' })

async function loadRules() {
  if (!props.datasetId) return
  loading.value = true; error.value = ''; result.value = null
  try {
    const res = await recommendApi.getAssociationRules(props.datasetId, {
      min_support: minSupport.value,
      min_confidence: minConfidence.value,
      min_lift: minLift.value,
    })
    if (res.data.error) {
      error.value = res.data.error
    } else {
      result.value = res.data
      await nextTick()
      renderNetwork()
    }
  } catch (e) {
    error.value = '请求失败: ' + (e.response?.data?.error || e.message)
  }
  loading.value = false
}

/** 使用 ECharts 渲染关联网络图 */
function renderNetwork() {
  if (!networkRef.value || !result.value?.network) return
  const echarts = (window).echarts
  if (!echarts) {
    import('echarts').then(ech => {
      const chart = ech.init(networkRef.value)
      buildNetworkChart(chart, result.value.network)
    })
    return
  }
  const chart = echarts.init(networkRef.value)
  buildNetworkChart(chart, result.value.network)
}

function buildNetworkChart(chart, network) {
  const option = {
    title: { text: '商品关联网络', left: 'center', textStyle: { fontSize: 14 } },
    tooltip: { formatter: p => `<b>${p.data.name}</b>${p.data.lift ? `<br/>提升度: ${p.data.lift}` : ''}` },
    series: [{
      type: 'graph', layout: 'force',
      symbolSize: 50,
      roam: true,
      label: { show: true, fontSize: 10 },
      edgeSymbol: ['none', 'arrow'],
      edgeLabel: { show: true, formatter: p => p.data.lift?.toFixed(1) || '' },
      force: { repulsion: 300, edgeLength: [80, 200] },
      data: network.nodes.map(n => ({ ...n, id: n.id, name: n.name })),
      links: network.links.map(l => ({
        source: l.source, target: l.target,
        value: l.value,
        lineStyle: { width: Math.min(l.value / 20, 8), color: l.lift > 3 ? '#f43f5e' : '#3b82f6' },
      })),
      lineStyle: { curveness: 0.2 },
    }],
  }
  chart.setOption(option)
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
.threshold-alert { margin-bottom: 16px; }
.summary-row { margin-bottom: 16px; }
.summary-card { text-align: center; }
.card-value { font-size: 24px; font-weight: 700; color: #0f172a; }
.card-label { font-size: 12px; color: #64748b; margin-top: 4px; }
.section-card { margin-bottom: 16px; }
.summary-alert { margin-top: 16px; }
.no-rules-tips { padding: 0 20px 10px; }
.no-rules-tips .tip-item { color: #475569; font-size: 13px; line-height: 1.8; }
.no-rules-tips .tip-suggest { color: #1e293b; font-size: 13px; }
.suggest-list { color: #64748b; font-size: 12px; padding-left: 20px; line-height: 2; }
</style>
