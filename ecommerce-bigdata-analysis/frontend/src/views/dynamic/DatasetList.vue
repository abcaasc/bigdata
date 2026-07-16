<template>
  <!--
    数据集列表页 — DatasetList
    展示所有已导入数据集，支持搜索、筛选领域、查看详情、删除、
    以及点击进入对应数据大屏。
  -->
  <div class="page-layout">
    <!-- 页面标题与操作 -->
    <div class="pg-header">
      <div>
        <h2 class="pg-title">数据集列表</h2>
        <p class="pg-desc">管理所有已导入的数据集，点击名称进入对应大屏</p>
      </div>
      <div class="pg-actions">
        <el-button type="warning" plain @click="openCrossAnalyze">
          <el-icon><Connection /></el-icon> 交叉分析
        </el-button>
        <el-button type="primary" @click="$router.push('/upload')">
          <el-icon><Upload /></el-icon> 上传数据
        </el-button>
      </div>
    </div>

    <!-- 筛选栏 -->
    <div class="filter-bar">
      <div class="filter-item">
        <span class="filter-label">搜索</span>
        <el-input
          v-model="searchKeyword"
          placeholder="数据集名称"
          clearable
          style="width: 200px"
          @input="onSearch"
          :prefix-icon="Search"
        />
      </div>
      <div class="filter-item">
        <span class="filter-label">领域</span>
        <el-select v-model="domainFilter" clearable placeholder="全部" style="width: 130px" @change="loadDatasets">
          <el-option label="电商" value="ecommerce" />
          <el-option label="气候" value="weather" />
          <el-option label="金融" value="finance" />
          <el-option label="教育" value="education" />
          <el-option label="医疗" value="medical" />
          <el-option label="通用" value="general" />
        </el-select>
      </div>
      <div class="filter-item">
        <span class="filter-label">状态</span>
        <el-select v-model="statusFilter" clearable placeholder="全部" style="width: 120px" @change="loadDatasets">
          <el-option label="已完成" value="completed" />
          <el-option label="处理中" value="processing" />
          <el-option label="失败" value="failed" />
        </el-select>
      </div>
      <el-button @click="loadDatasets" :icon="Refresh">刷新</el-button>
    </div>

    <!-- 数据集表格 -->
    <el-table
      :data="datasets"
      v-loading="loading"
      stripe
      style="width: 100%"
      @row-dblclick="enterDashboard"
    >
      <!-- 数据集名称（可点击进入大屏） -->
      <el-table-column label="数据集名称" min-width="200">
        <template #default="{ row }">
          <el-link type="primary" :underline="'never'" @click="enterDashboard(row)" class="ds-name">
            {{ row.name }}
          </el-link>
        </template>
      </el-table-column>

      <!-- 类型/格式 -->
      <el-table-column prop="file_type" label="格式" width="80" />

      <!-- 数据规模 -->
      <el-table-column label="数据量" width="150">
        <template #default="{ row }">
          {{ row.row_count?.toLocaleString() || '-' }} 行
          × {{ row.column_count || '-' }} 列
        </template>
      </el-table-column>

      <!-- 业务领域 -->
      <el-table-column label="领域" width="110">
        <template #default="{ row }">
          <el-tag :type="domainTagType(row.domain)" size="small">
            {{ row.domain_display || row.domain }}
          </el-tag>
        </template>
      </el-table-column>

      <!-- 导入进度 -->
      <el-table-column label="进度" width="160">
        <template #default="{ row }">
          <div class="progress-cell">
            <el-progress
              :percentage="row.progress || (row.status === 'completed' ? 100 : row.status === 'processing' ? 50 : 0)"
              :status="row.status === 'completed' ? 'success' : row.status === 'failed' ? 'exception' : undefined"
              :stroke-width="6"
              style="width: 100px"
            />
            <span class="progress-status">{{ row.status_display || row.status }}</span>
          </div>
        </template>
      </el-table-column>

      <!-- 创建时间 -->
      <el-table-column label="创建时间" width="170">
        <template #default="{ row }">{{ formatDate(row.created_at) }}</template>
      </el-table-column>

      <!-- 操作 -->
      <el-table-column label="操作" width="180" fixed="right">
        <template #default="{ row }">
          <el-button type="primary" link size="small" @click="enterDashboard(row)">
            进入大屏
          </el-button>
          <el-button type="success" link size="small" @click="analyzeDataset(row)">
            分析
          </el-button>
          <el-button type="warning" link size="small" @click="mlAnalyzeDataset(row)" :loading="mlLoadingId === row.id">
            ML分析
          </el-button>
          <el-popconfirm
            title="确认删除此数据集？删除后不可恢复。"
            @confirm="deleteDataset(row)"
          >
            <template #reference>
              <el-button type="danger" link size="small">删除</el-button>
            </template>
          </el-popconfirm>
        </template>
      </el-table-column>
    </el-table>

    <!-- 空状态 -->
    <el-empty v-if="!datasets.length && !loading" description="暂无数据集" />

    <!-- 分页 -->
    <div class="pagination-wrap" v-if="total > pageSize">
      <el-pagination
        v-model:current-page="currentPage"
        :page-size="pageSize"
        :total="total"
        layout="total, prev, pager, next"
        @current-change="loadDatasets"
      />
    </div>
  </div>

  <!-- ====== 交叉分析弹窗 ====== -->
  <el-dialog
    v-model="showCrossDialog"
    title="数据集交叉关联分析"
    width="720px"
    top="5vh"
    destroy-on-close
  >
    <div v-if="!crossReport" class="cross-select">
      <p class="cross-hint">请选择至少两个数据集，系统将自动发现关联键、共同列和可 join 方案。</p>
      <el-checkbox-group v-model="crossSelectedIds" class="cross-list">
        <el-checkbox
          v-for="ds in datasets"
          :key="ds.id"
          :label="ds.id"
          :disabled="ds.status !== 'completed'"
        >
          {{ ds.name }} ({{ ds.row_count?.toLocaleString() || 0 }} 行 × {{ ds.column_count || 0 }} 列)
        </el-checkbox>
      </el-checkbox-group>
    </div>

    <div v-else class="cross-report">
      <el-alert
        v-if="crossReport.summary?.points?.length"
        :title="crossReport.summary.recommendation"
        type="info"
        show-icon
        :closable="false"
        class="cross-summary"
      />
      <ul class="cross-points">
        <li v-for="(point, idx) in crossReport.summary?.points || []" :key="idx">{{ point }}</li>
      </ul>

      <el-collapse v-model="crossActivePanels">
        <el-collapse-item title="🔗 推荐关联键" name="keys">
          <el-empty v-if="!crossReport.candidate_keys?.length" description="未找到合适关联键" />
          <el-tag v-for="key in crossReport.candidate_keys" :key="key" type="success" class="cross-tag">{{ key }}</el-tag>
        </el-collapse-item>

        <el-collapse-item title="📊 列相似度" name="similarity">
          <el-table :data="crossReport.column_similarity || []" size="small" border>
            <el-table-column prop="pair" label="数据集对" min-width="160">
              <template #default="{ row }">{{ row.pair.join(' ↔ ') }}</template>
            </el-table-column>
            <el-table-column prop="jaccard_similarity" label="Jaccard 相似度" width="140" />
            <el-table-column prop="common_columns" label="共同列" min-width="200">
              <template #default="{ row }">{{ row.common_columns.join(', ') || '-' }}</template>
            </el-table-column>
          </el-table>
        </el-collapse-item>

        <el-collapse-item title="📈 跨数据集数值相关性" name="correlation">
          <el-table :data="crossReport.numeric_correlations || []" size="small" border>
            <el-table-column prop="pair" label="数据集对" min-width="160">
              <template #default="{ row }">{{ row.pair.join(' ↔ ') }}</template>
            </el-table-column>
            <el-table-column prop="column" label="字段" width="120" />
            <el-table-column prop="pearson" label="Pearson" width="100" />
            <el-table-column prop="relationship" label="关系" width="100" />
            <el-table-column prop="sample_size" label="样本量" width="90" />
          </el-table>
        </el-collapse-item>

        <el-collapse-item title="🤝 Join 建议" name="join">
          <el-empty v-if="!crossReport.join_suggestions?.length" description="暂无明确 join 建议" />
          <el-descriptions v-for="s in crossReport.join_suggestions" :key="s.left + s.right" :column="2" size="small" border class="cross-join">
            <el-descriptions-item label="左表">{{ s.left }}</el-descriptions-item>
            <el-descriptions-item label="右表">{{ s.right }}</el-descriptions-item>
            <el-descriptions-item label="推荐关联键">{{ s.recommended_key }}</el-descriptions-item>
            <el-descriptions-item label="建议 Join 类型">{{ s.join_type }}</el-descriptions-item>
            <el-descriptions-item label="理由" :span="2">{{ s.reason }}</el-descriptions-item>
          </el-descriptions>
        </el-collapse-item>

        <el-collapse-item title="🔢 行级重叠估算" name="overlap">
          <el-table :data="crossReport.row_overlap_estimate || []" size="small" border>
            <el-table-column prop="pair" label="数据集对" min-width="160">
              <template #default="{ row }">{{ row.pair.join(' ↔ ') }}</template>
            </el-table-column>
            <el-table-column prop="estimated_overlap_count" label="估算重叠行数" width="130" />
            <el-table-column prop="estimated_overlap_ratio" label="估算重叠率" width="120">
              <template #default="{ row }">{{ (row.estimated_overlap_ratio * 100).toFixed(1) }}%</template>
            </el-table-column>
            <el-table-column prop="method" label="方法" width="120" />
          </el-table>
        </el-collapse-item>
      </el-collapse>
    </div>

    <template #footer>
      <el-button v-if="crossReport" @click="crossReport = null; crossSelectedIds = []">重新选择</el-button>
      <el-button @click="showCrossDialog = false">关闭</el-button>
      <el-button v-if="!crossReport" type="primary" :loading="crossLoading" :disabled="crossSelectedIds.length < 2" @click="runCrossAnalyze">
        开始分析
      </el-button>
    </template>
  </el-dialog>

  <!-- ====== ML 深度分析报告弹窗 ====== -->
  <el-dialog
    v-model="showMLReport"
    :title="'ML 深度数据分析报告'"
    width="800px"
    top="5vh"
    destroy-on-close
  >
    <div v-if="mlReportData" class="ml-report">
      <!-- 概览统计 -->
      <el-descriptions :column="4" size="small" border class="ml-summary">
        <el-descriptions-item label="数据行数">{{ mlReportData.shape?.rows || '-' }}</el-descriptions-item>
        <el-descriptions-item label="数据列数">{{ mlReportData.shape?.cols || '-' }}</el-descriptions-item>
        <el-descriptions-item label="数据质量">{{ mlReportData.quality_score }}分</el-descriptions-item>
        <el-descriptions-item label="分析时间">{{ mlReportData.timestamp?.slice(5,16) }}</el-descriptions-item>
      </el-descriptions>

      <!-- 描述性统计 -->
      <el-collapse v-model="mlActivePanels" class="ml-collapse">
        <el-collapse-item title="📊 描述性统计" name="descriptive">
          <el-descriptions :column="3" size="small" border v-if="mlReportData.descriptive">
            <el-descriptions-item label="总行数">{{ mlReportData.descriptive.total_rows }}</el-descriptions-item>
            <el-descriptions-item label="总列数">{{ mlReportData.descriptive.total_columns }}</el-descriptions-item>
            <el-descriptions-item label="数值列">{{ mlReportData.descriptive.numeric_columns }}</el-descriptions-item>
            <el-descriptions-item label="分类列">{{ mlReportData.descriptive.categorical_columns }}</el-descriptions-item>
            <el-descriptions-item label="缺失单元">{{ mlReportData.descriptive.null_cells }}</el-descriptions-item>
            <el-descriptions-item label="缺失率">{{ (mlReportData.descriptive.null_ratio * 100).toFixed(1) }}%</el-descriptions-item>
            <el-descriptions-item label="重复行">{{ mlReportData.descriptive.duplicate_rows }}</el-descriptions-item>
            <el-descriptions-item label="数据密度">{{ (mlReportData.descriptive.density * 100).toFixed(1) }}%</el-descriptions-item>
            <el-descriptions-item label="内存占用">{{ mlReportData.descriptive.memory_mb }}MB</el-descriptions-item>
          </el-descriptions>
        </el-collapse-item>

        <el-collapse-item title="🔍 异常检测" name="anomalies">
          <div v-if="mlReportData.anomalies?.summary">
            <el-alert
              :title="`发现 ${mlReportData.anomalies.summary.total_anomalies} 个异常值，涉及 ${mlReportData.anomalies.summary.affected_columns} 个字段`"
              :type="mlReportData.anomalies.summary.total_anomalies > 100 ? 'warning' : 'info'"
              show-icon
              :closable="false"
            />
            <el-table :data="mlReportData.anomalies.records || []" size="small" max-height="300" class="ml-table">
              <el-table-column prop="column" label="字段" width="120" />
              <el-table-column prop="iqr_anomalies" label="IQR异常数" width="100" />
              <el-table-column prop="zscore_anomalies" label="Z异常数" width="100" />
              <el-table-column prop="anomaly_ratio" label="异常率" width="80">
                <template #default="{ row }">{{ (row.anomaly_ratio * 100).toFixed(1) }}%</template>
              </el-table-column>
              <el-table-column label="IQR范围" min-width="180">
                <template #default="{ row }">{{ row.iqr_range?.[0]?.toFixed(2) }} ~ {{ row.iqr_range?.[1]?.toFixed(2) }}</template>
              </el-table-column>
            </el-table>
          </div>
          <el-empty v-else description="未发现明显异常" />
        </el-collapse-item>

        <el-collapse-item title="📈 相关性分析" name="correlation">
          <div v-if="mlReportData.correlation?.high_correlations?.length > 0">
            <el-table :data="mlReportData.correlation.high_correlations" size="small" max-height="300" class="ml-table">
              <el-table-column prop="var1" label="变量1" width="120" />
              <el-table-column prop="var2" label="变量2" width="120" />
              <el-table-column prop="correlation" label="相关系数" width="100">
                <template #default="{ row }">{{ row.correlation.toFixed(4) }}</template>
              </el-table-column>
              <el-table-column prop="strength" label="强度" width="100" />
              <el-table-column prop="interpretation" label="解释" min-width="200" />
            </el-table>
          </div>
          <el-empty v-else description="未发现高相关对" />
        </el-collapse-item>

        <el-collapse-item title="🧠 ML 特征建议" name="ml">
          <div v-if="mlReportData.ml_suggestions?.length > 0">
            <el-table :data="mlReportData.ml_suggestions" size="small" class="ml-table">
              <el-table-column label="类型" width="80">
                <template #default="{ row }">
                  <el-tag :type="row.type === 'warning' ? 'warning' : 'info'" size="small">{{ row.type }}</el-tag>
                </template>
              </el-table-column>
              <el-table-column prop="title" label="建议" width="150" />
              <el-table-column prop="detail" label="说明" min-width="300" />
              <el-table-column prop="action" label="建议操作" width="100" />
            </el-table>
          </div>
        </el-collapse-item>

        <el-collapse-item title="📉 数值分布" name="numeric" v-if="mlReportData.numeric_summary">
          <el-table :data="Object.entries(mlReportData.numeric_summary).map(([k,v])=>({name:k,...v}))" size="small" max-height="400" class="ml-table">
            <el-table-column prop="name" label="字段" width="120" />
            <el-table-column prop="count" label="数量" width="70" />
            <el-table-column prop="mean" label="均值" width="90" />
            <el-table-column prop="std" label="标准差" width="90" />
            <el-table-column prop="min" label="最小" width="90" />
            <el-table-column prop="max" label="最大" width="90" />
            <el-table-column prop="median" label="中位数" width="90" />
            <el-table-column prop="skewness" label="偏度" width="70" />
            <el-table-column prop="distribution_type" label="分布类型" width="100" />
          </el-table>
        </el-collapse-item>

        <!-- ★ ML 聚类分析 -->
        <el-collapse-item title="🔵 K-Means 聚类" name="clustering" v-if="mlReportData.ml_algorithms?.clustering?.status==='success'">
          <el-descriptions :column="3" size="small" border>
            <el-descriptions-item label="算法">{{ mlReportData.ml_algorithms.clustering.algorithm }}</el-descriptions-item>
            <el-descriptions-item label="簇数">{{ mlReportData.ml_algorithms.clustering.n_clusters }}</el-descriptions-item>
            <el-descriptions-item label="样本量">{{ mlReportData.ml_algorithms.clustering.n_samples }}</el-descriptions-item>
            <el-descriptions-item label="轮廓系数">{{ mlReportData.ml_algorithms.clustering.silhouette_score }}</el-descriptions-item>
            <el-descriptions-item label="方差比">{{ mlReportData.ml_algorithms.clustering.variance_ratio }}</el-descriptions-item>
            <el-descriptions-item label="特征数">{{ mlReportData.ml_algorithms.clustering.n_features }}</el-descriptions-item>
          </el-descriptions>
          <div class="ml-interpret">{{ mlReportData.ml_algorithms.clustering.interpretation }}</div>
          <el-table :data="mlReportData.ml_algorithms.clustering.cluster_sizes.map((s,i)=>({cluster:`簇${i+1}`,size:s}))" size="small" max-height="200" class="ml-table">
            <el-table-column prop="cluster" label="簇" width="80" />
            <el-table-column prop="size" label="样本数" width="100" />
          </el-table>
          <div class="ml-hint">聚类将数据按特征相似度自动分组，每组的特征均值见上方</div>
        </el-collapse-item>

        <!-- ★ ML 分类分析 -->
        <el-collapse-item title="🎯 KNN 分类" name="classification" v-if="mlReportData.ml_algorithms?.classification?.status==='success'">
          <el-descriptions :column="3" size="small" border>
            <el-descriptions-item label="算法">{{ mlReportData.ml_algorithms.classification.algorithm }}</el-descriptions-item>
            <el-descriptions-item label="目标">{{ mlReportData.ml_algorithms.classification.target_column }}</el-descriptions-item>
            <el-descriptions-item label="类别数">{{ mlReportData.ml_algorithms.classification.n_classes }}</el-descriptions-item>
            <el-descriptions-item label="准确率"><el-tag :type="(mlReportData.ml_algorithms.classification.accuracy||0) > 0.6 ? 'success' : 'warning'" size="small">{{ mlReportData.ml_algorithms.classification.accuracy_label }}</el-tag></el-descriptions-item>
            <el-descriptions-item label="训练集">{{ mlReportData.ml_algorithms.classification.train_size }}条</el-descriptions-item>
            <el-descriptions-item label="测试集">{{ mlReportData.ml_algorithms.classification.test_size }}条</el-descriptions-item>
          </el-descriptions>
          <div class="ml-hint">KNN 通过寻找最近邻样本投票预测分类，准确率 > 60% 表示有预测价值</div>
        </el-collapse-item>

        <!-- ★ ML 回归分析 -->
        <el-collapse-item title="📈 线性回归" name="regression" v-if="mlReportData.ml_algorithms?.regression?.status==='success'">
          <el-descriptions :column="3" size="small" border>
            <el-descriptions-item label="算法">{{ mlReportData.ml_algorithms.regression.algorithm }}</el-descriptions-item>
            <el-descriptions-item label="目标">{{ mlReportData.ml_algorithms.regression.target_column }}</el-descriptions-item>
            <el-descriptions-item label="样本量">{{ mlReportData.ml_algorithms.regression.n_samples }}</el-descriptions-item>
            <el-descriptions-item label="R²"><el-tag :type="(mlReportData.ml_algorithms.regression.r2_score||0) > 0.6 ? 'success' : (mlReportData.ml_algorithms.regression.r2_score||0) > 0.3 ? 'warning' : 'info'" size="small">{{ mlReportData.ml_algorithms.regression.r2_score }}</el-tag></el-descriptions-item>
            <el-descriptions-item label="调整R²">{{ mlReportData.ml_algorithms.regression.adj_r2_score }}</el-descriptions-item>
            <el-descriptions-item label="RMSE">{{ mlReportData.ml_algorithms.regression.rmse }}</el-descriptions-item>
          </el-descriptions>
          <div class="ml-interpret">{{ mlReportData.ml_algorithms.regression.interpretation }}</div>
          <div v-if="mlReportData.ml_algorithms.regression.feature_importance?.length" class="ml-section">
            <div class="ml-subtitle">特征重要性</div>
            <el-table :data="mlReportData.ml_algorithms.regression.feature_importance" size="small" max-height="200" class="ml-table">
              <el-table-column prop="feature" label="特征" min-width="120" />
              <el-table-column prop="coefficient" label="系数" width="100" />
              <el-table-column prop="importance" label="重要性" width="80" />
            </el-table>
          </div>
        </el-collapse-item>
      </el-collapse>
    </div>
    <template #footer>
      <el-button @click="showMLReport = false">关闭</el-button>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { Search, Upload, Refresh, Connection } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import importApi from '@/api/import'
import insightsApi from '@/api/insights'

const router = useRouter()

// ====== 数据与筛选状态 ======
const datasets = ref([])
const loading = ref(false)
const searchKeyword = ref('')
const domainFilter = ref('')
const statusFilter = ref('')
const currentPage = ref(1)
const pageSize = ref(20)
const total = ref(0)

/** 格式化日期 */
function formatDate(d) {
  if (!d) return '-'
  return new Date(d).toLocaleString('zh-CN', { hour12: false })
}

/** 领域对应的标签颜色 */
function domainTagType(domain) {
  const map = {
    ecommerce: 'success',
    weather: 'info',
    finance: 'warning',
    education: 'primary',
    medical: 'danger',
    general: '',
  }
  return map[domain] || ''
}

/** 搜索防抖 */
let searchTimer = null
function onSearch() {
  clearTimeout(searchTimer)
  searchTimer = setTimeout(() => {
    currentPage.value = 1
    loadDatasets()
  }, 300)
}

/**
 * 加载数据集列表
 */
async function loadDatasets() {
  loading.value = true
  try {
    const params = {
      page: currentPage.value,
      page_size: pageSize.value,
    }
    if (domainFilter.value) params.domain = domainFilter.value
    if (statusFilter.value) params.status = statusFilter.value
    if (searchKeyword.value) params.search = searchKeyword.value

    const res = await importApi.getDatasets(params)
    // 兼容分页和非分页响应
    if (Array.isArray(res.data)) {
      datasets.value = res.data
      total.value = res.data.length
    } else {
      datasets.value = res.data.results || res.data || []
      total.value = res.data.count || datasets.value.length
    }
  } catch (e) {
    ElMessage.error('加载数据集列表失败')
  } finally {
    loading.value = false
  }
}

/**
 * 点击进入对应数据大屏
 */
function enterDashboard(row) {
  router.push(`/dashboard/${row.id}`)
}

/**
 * 触发智能分析
 */
async function analyzeDataset(row) {
  try {
    const res = await insightsApi.generateInsights(row.id)
    if (res.data.report_id) {
      ElMessage.success('分析完成')
      router.push(`/insights/${res.data.report_id}`)
    } else {
      ElMessage.success('分析请求已提交')
    }
  } catch (e) {
    ElMessage.error('分析失败: ' + (e.response?.data?.error || e.message))
  }
}

/**
 * 删除数据集
 */
async function deleteDataset(row) {
  try {
    await importApi.deleteDataset(row.id)
    ElMessage.success('已删除')
    loadDatasets()
  } catch (e) {
    ElMessage.error('删除失败')
  }
}

/** ML 深度学习分析 */
const mlLoadingId = ref(null)
async function mlAnalyzeDataset(row) {
  mlLoadingId.value = row.id
  try {
    const res = await importApi.mlAnalyze(row.id)
    if (res.data.status === 'success' || res.data.descriptive) {
      const s = res.data.descriptive || {}
      ElMessage.success(`ML分析完成: ${s.total_rows || 0}行, 质量评分${res.data.quality_score || 0}`)
      // 刷新数据集列表以更新状态
      loadDatasets()
      // 打开 ML 报告弹窗
      showMLReport.value = true
      mlReportData.value = res.data
    } else if (res.data.error) {
      ElMessage.error('ML分析失败: ' + res.data.error)
    }
  } catch (e) {
    ElMessage.error('ML分析失败: ' + (e.response?.data?.error || e.message))
  } finally {
    mlLoadingId.value = null
  }
}

// ML 报告弹窗
const showMLReport = ref(false)
const mlReportData = ref(null)
const mlActivePanels = ref(['descriptive', 'anomalies'])

// 交叉分析弹窗
const showCrossDialog = ref(false)
const crossSelectedIds = ref([])
const crossReport = ref(null)
const crossLoading = ref(false)
const crossActivePanels = ref(['keys', 'similarity', 'join'])

function openCrossAnalyze() {
  showCrossDialog.value = true
  crossSelectedIds.value = []
  crossReport.value = null
}

async function runCrossAnalyze() {
  crossLoading.value = true
  try {
    const res = await importApi.crossAnalyze(crossSelectedIds.value)
    if (res.data.status === 'success') {
      crossReport.value = res.data
      ElMessage.success('交叉分析完成')
    } else {
      ElMessage.error('交叉分析失败: ' + (res.data.error || '未知错误'))
    }
  } catch (e) {
    ElMessage.error('交叉分析失败: ' + (e.response?.data?.error || e.message))
  } finally {
    crossLoading.value = false
  }
}

/** 领域筛选变化 */
function onDomainChange() {
  currentPage.value = 1
  loadDatasets()
}

/** 状态筛选变化 */
function onStatusChange() {
  currentPage.value = 1
  loadDatasets()
}

onMounted(loadDatasets)
</script>

<style scoped>
@import '../page-shared.css';

.pg-actions { display: flex; gap: 8px; }

.filter-bar { margin-bottom: 16px; }

.ds-name { font-weight: 600; }

.progress-cell {
  display: flex;
  align-items: center;
  gap: 8px;
}
.progress-status {
  font-size: 12px;
  color: var(--text-tertiary);
  white-space: nowrap;
}

.pagination-wrap {
  display: flex;
  justify-content: center;
  padding: 20px 0;
}

.ml-report { padding: 8px; }
.ml-summary { margin-bottom: 16px; }
.ml-collapse { margin-top: 12px; }
.ml-table { margin-top: 8px; }
.ml-interpret { font-size: 13px; color: #0891b2; margin: 10px 0; padding: 8px 12px; background: #ecfeff; border-radius: 6px; }
.ml-hint { font-size: 12px; color: #64748b; margin-top: 6px; }
.ml-section { margin-top: 12px; }
.ml-subtitle { font-size: 13px; font-weight: 600; color: #0f172a; margin-bottom: 4px; }

.cross-select { padding: 8px; }
.cross-hint { color: #64748b; font-size: 13px; margin-bottom: 12px; }
.cross-list { display: flex; flex-direction: column; gap: 8px; }
.cross-report { padding: 8px; }
.cross-summary { margin-bottom: 12px; }
.cross-points { margin: 0 0 16px 16px; padding: 0; color: #334155; font-size: 13px; line-height: 1.8; }
.cross-tag { margin: 0 8px 8px 0; }
.cross-join { margin-bottom: 12px; }
</style>
