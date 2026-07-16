<template>
  <div class="page-layout">
    <div class="pg-header">
      <div>
        <h2 class="pg-title">数据驾驶舱</h2>
        <p class="pg-desc">系统概览 · 点击统计卡片进入管理</p>
      </div>
      <div class="pg-actions">
        <span class="last-update" v-if="lastUpdate">上次更新：{{ lastUpdate }}</span>
        <el-button size="small" :icon="Refresh" @click="loadData" :loading="loading" circle />
      </div>
    </div>

    <!-- 系统统计（可点击） -->
    <el-row :gutter="16" class="stat-row">
      <el-col :span="6" v-for="(s, idx) in systemStats" :key="s.label">
        <el-card shadow="hover" class="stat-card clickable" :class="{ 'stat-active': idx === 0 && datasetDrawer }" @click="handleStatClick(idx)">
          <div class="stat-icon" :style="{background:s.color}">
            <el-icon :size="22"><component :is="s.icon" /></el-icon>
          </div>
          <div>
            <div class="stat-number">{{ s.value }}</div>
            <div class="stat-label">{{ s.label }}</div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 快捷操作 -->
    <el-card shadow="never" class="quick-card">
      <div class="quick-actions">
        <el-button type="primary" size="large" @click="$router.push('/upload')">
          <el-icon><Upload /></el-icon> 上传数据集
        </el-button>
        <el-button size="large" @click="$router.push('/analysis')">
          <el-icon><DataAnalysis /></el-icon> 智能分析
        </el-button>
        <el-button size="large" @click="$router.push('/reports')">
          <el-icon><Tickets /></el-icon> 报告中心
        </el-button>
        <el-button size="large" @click="compareDrawer=true">
          <el-icon><Histogram /></el-icon> 对比分析
        </el-button>
      </div>
    </el-card>

    <!-- KPI 下钻弹窗 -->
    <DetailDialog v-model="drillVisible" :datasetId="drillDatasetId" :name="drillDatasetName" />

    <!-- 数据集概览网格 -->
    <h3 class="section-title"><el-icon><FolderOpened /></el-icon> 数据集概览</h3>
    <div v-loading="loading">
      <el-row :gutter="16" v-if="datasets.length">
        <el-col :span="8" v-for="ds in datasets" :key="ds.id" class="ds-col">
          <el-card shadow="hover" class="ds-card" @click="$router.push('/dashboard/'+ds.id)">
            <div class="ds-card-header">
              <DomainBadge :domain="ds.domain" />
              <span class="ds-name">{{ ds.name }}</span>
            </div>
            <div class="ds-card-body">
              <div class="ds-stat"><span class="ds-label">行数</span><span>{{ ds.row_count?.toLocaleString() || '-' }}</span></div>
              <div class="ds-stat"><span class="ds-label">列数</span><span>{{ ds.column_count || '-' }}</span></div>
              <div class="ds-stat"><span class="ds-label">状态</span><el-tag :type="ds.status==='completed'?'success':'info'" size="small">{{ ds.status_display }}</el-tag></div>
            </div>
            <div class="ds-actions" @click.stop>
              <el-button text type="primary" size="small" @click="$router.push('/dashboard/'+ds.id)">进入大屏</el-button>
              <el-button text type="success" size="small" @click="$router.push('/analysis/'+ds.id)">分析</el-button>
            </div>
          </el-card>
        </el-col>
      </el-row>
      <el-empty v-if="!datasets.length && !loading" description="暂无数据集">
        <el-button type="primary" @click="$router.push('/upload')">上传数据</el-button>
      </el-empty>
    </div>

    <!-- ====== 数据集管理抽屉 ====== -->
    <el-drawer v-model="datasetDrawer" title="数据中心" size="60%" direction="rtl">
      <div class="drawer-body">
        <div class="drawer-toolbar">
          <el-input v-model="dsSearch" placeholder="搜索" clearable style="width:180px" @input="dsPage=1;loadDsList()" :prefix-icon="Search" />
          <el-select v-model="dsDomain" clearable placeholder="领域" style="width:110px" @change="dsPage=1;loadDsList()">
            <el-option label="电商" value="ecommerce" /><el-option label="气候" value="weather" />
            <el-option label="金融" value="finance" /><el-option label="教育" value="education" />
            <el-option label="医疗" value="medical" /><el-option label="通用" value="general" />
          </el-select>
          <el-select v-model="dsStatus" clearable placeholder="状态" style="width:100px" @change="dsPage=1;loadDsList()">
            <el-option label="已完成" value="completed" /><el-option label="处理中" value="processing" /><el-option label="失败" value="failed" />
          </el-select>
          <el-button @click="loadDsList" :icon="Refresh">刷新</el-button>
        </div>
        <el-table :data="dsList" v-loading="dsLoading" stripe style="width:100%" @row-dblclick="goDsDashboard">
          <el-table-column label="名称" min-width="160">
            <template #default="{row}"><el-link type="primary" :underline="'never'" @click="goDsDashboard(row)">{{ row.name }}</el-link></template>
          </el-table-column>
          <el-table-column prop="file_type" label="格式" width="70" />
          <el-table-column label="规模" width="130">
            <template #default="{row}">{{ row.row_count?.toLocaleString()||'-' }}行 × {{ row.column_count||'-' }}列</template>
          </el-table-column>
          <el-table-column label="领域" width="90">
            <template #default="{row}"><el-tag :type="dsTagType(row.domain)" size="small">{{ row.domain_display||row.domain }}</el-tag></template>
          </el-table-column>
          <el-table-column label="状态" width="80">
            <template #default="{row}"><el-tag :type="row.status==='completed'?'success':'info'" size="small">{{ row.status_display }}</el-tag></template>
          </el-table-column>
          <el-table-column label="创建时间" width="140">
            <template #default="{row}">{{ formatDate(row.created_at) }}</template>
          </el-table-column>
          <el-table-column label="操作" width="150" fixed="right">
            <template #default="{row}">
              <el-button link type="primary" size="small" @click="goDsDashboard(row)">大屏</el-button>
              <el-button link type="success" size="small" @click="goDsAnalysis(row)">分析</el-button>
              <el-popconfirm title="确认删除？" @confirm="deleteDataset(row)">
                <template #reference><el-button link type="danger" size="small">删除</el-button></template>
              </el-popconfirm>
            </template>
          </el-table-column>
        </el-table>
        <div class="drawer-pagination" v-if="dsTotal > dsPageSize">
          <el-pagination v-model:current-page="dsPage" :page-size="dsPageSize" :total="dsTotal" layout="total,prev,pager,next" @current-change="loadDsList" />
        </div>
      </div>
    </el-drawer>

    <!-- ====== 对比分析抽屉 ====== -->
    <el-drawer v-model="compareDrawer" title="对比分析" size="50%" direction="rtl">
      <div class="drawer-body">
        <el-form label-width="90px">
          <el-form-item label="选择数据集">
            <el-select v-model="compareIds" multiple :max="4" placeholder="选 2-4 个" style="width:100%">
              <el-option v-for="ds in datasets" :key="ds.id" :label="ds.name" :value="ds.id" />
            </el-select>
            <div class="select-hint">已选 {{ compareIds.length }} 个</div>
          </el-form-item>
          <el-form-item>
            <el-button type="primary" :disabled="compareIds.length<2" @click="doCompare" :loading="comparing">{{ comparing?'分析中...':'开始对比' }}</el-button>
          </el-form-item>
        </el-form>
        <div v-if="compareResult" class="compare-result fade-in">
          <el-row :gutter="12">
            <el-col v-for="(ds,i) in compareResult.datasets" :key="i" :span="24/compareResult.datasets.length">
              <el-card shadow="never" class="cp-card">
                <template #header><DomainBadge :domain="ds.domain" /> {{ ds.name }}</template>
                <div class="cp-stats">
                  <div v-for="(v,k) in ds.stats" :key="k" class="cp-item"><span class="cp-lbl">{{ k }}</span><span class="cp-val">{{ v }}</span></div>
                </div>
              </el-card>
            </el-col>
          </el-row>
          <el-card shadow="never" class="cp-diff">
            <template #header>维度差异对比</template>
            <el-table :data="compareResult.diffs" border stripe size="small">
              <el-table-column prop="dimension" label="维度" />
              <el-table-column v-for="(ds,i) in compareResult.datasets" :key="i" :label="ds.name" min-width="90">
                <template #default="{row}"><span :class="{ highlight: row.isHighlight }">{{ row.values[i]||'-' }}</span></template>
              </el-table-column>
            </el-table>
          </el-card>
        </div>
      </div>
    </el-drawer>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import { FolderOpened, Upload, DataAnalysis, Tickets, Histogram, User, DataBoard, Search, Refresh } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import importApi from '@/api/import'
import insightsApi from '@/api/insights'
import DomainBadge from '@/components/DomainBadge.vue'
import DetailDialog from '@/components/DetailDialog.vue'

const router = useRouter()
const datasets = ref([])
const loading = ref(false)
const lastUpdate = ref('')
const drillVisible = ref(false)
const drillDatasetId = ref(null)
const drillDatasetName = ref('')
const systemStats = ref([
  { label:'数据集总数', value:'-', icon:FolderOpened, color:'#06b6d4' },
  { label:'总数据行数', value:'-', icon:DataBoard, color:'#8b5cf6' },
  { label:'分析报告数', value:'-', icon:Tickets, color:'#10b981' },
  { label:'活跃用户', value:'-', icon:User, color:'#f59e0b' },
])

let autoTimer = null
const REFRESH_INTERVAL = 30000  // 30秒自动刷新

async function loadData() {
  loading.value = true
  try {
    const res = await importApi.getDatasets()
    const all = Array.isArray(res.data) ? res.data : (res.data.results || [])
    datasets.value = all
    systemStats.value[0].value = all.length
    const totalRows = all.reduce((s,d) => s + (d.row_count || 0), 0)
    systemStats.value[1].value = totalRows > 10000 ? (totalRows/10000).toFixed(1)+'万' : (totalRows||'-')
    systemStats.value[2].value = '-'
    systemStats.value[3].value = '-'
    lastUpdate.value = new Date().toLocaleTimeString('zh-CN', { hour12: false })
  } catch(e) { ElMessage.error('加载失败') }
  finally { loading.value = false }
}

onMounted(() => {
  loadData()
  // 自动刷新定时器
  autoTimer = setInterval(loadData, REFRESH_INTERVAL)
})

onUnmounted(() => {
  if (autoTimer) clearInterval(autoTimer)
})

// ====== 数据集管理抽屉 ======
const datasetDrawer = ref(false)
const dsSearch = ref('')
const dsDomain = ref('')
const dsStatus = ref('')
const dsList = ref([])
const dsLoading = ref(false)
const dsPage = ref(1)
const dsPageSize = ref(20)
const dsTotal = ref(0)

function handleStatClick(idx) {
  if (idx === 0) { datasetDrawer.value = true; loadDsList() }
  else if (idx === 1 && datasets.value.length > 0) {
    const top = datasets.value.reduce((a, b) => ((a.row_count||0) > (b.row_count||0) ? a : b))
    drillDatasetId.value = top.id
    drillDatasetName.value = top.name
    drillVisible.value = true
  }
  else if (idx >= 2) {
    ElMessage.info('该指标待开发')
  }
}
async function loadDsList() {
  dsLoading.value = true
  try {
    const params = { page: dsPage.value, page_size: dsPageSize.value }
    if (dsSearch.value) params.search = dsSearch.value
    if (dsDomain.value) params.domain = dsDomain.value
    if (dsStatus.value) params.status = dsStatus.value
    const res = await importApi.getDatasets(params)
    if (Array.isArray(res.data)) { dsList.value = res.data; dsTotal.value = res.data.length }
    else { dsList.value = res.data.results || []; dsTotal.value = res.data.count || dsList.value.length }
  } catch(e) { ElMessage.error('加载失败') }
  finally { dsLoading.value = false }
}
function dsTagType(d) { return { ecommerce:'success',weather:'info',finance:'warning',education:'primary',medical:'danger' }[d]||'' }
function formatDate(d) { return d ? new Date(d).toLocaleString('zh-CN',{hour12:false}) : '-' }
function goDsDashboard(r) { datasetDrawer.value = false; router.push('/dashboard/'+r.id) }
function goDsAnalysis(r) { datasetDrawer.value = false; router.push('/analysis/'+r.id) }
async function deleteDataset(r) {
  try {
    await importApi.deleteDataset(r.id)
    ElMessage.success('已删除')
    loadData()   // 刷新主页面
    loadDsList() // 刷新抽屉列表
  } catch(e) { ElMessage.error('删除失败') }
}

// ====== 对比分析抽屉 ======
const compareDrawer = ref(false)
const compareIds = ref([])
const comparing = ref(false)
const compareResult = ref(null)
async function doCompare() {
  if (compareIds.value.length < 2) return
  comparing.value = true
  try {
    const items = await Promise.all(compareIds.value.map(async id => {
      const res = await importApi.getDataset(id)
      return res.data
    }))
    compareResult.value = {
      datasets: items.map(d => ({
        name: d.name, domain: d.domain,
        stats: {
          '行数': (d.row_count || 0).toLocaleString(),
          '列数': d.column_count || '-',
          '质量分': d.quality_score != null ? Math.round(d.quality_score) : '-',
          '格式': d.file_type || '-',
        },
      })),
      diffs: [
        { dimension: '数据量', values: items.map(d => (d.row_count || 0).toLocaleString()+' 行'), isHighlight: true },
        { dimension: '字段数', values: items.map(d => (d.column_count || '-')+' 列'), isHighlight: true },
        { dimension: '质量评分', values: items.map(d => d.quality_score != null ? Math.round(d.quality_score)+' 分' : '-'), isHighlight: false },
        { dimension: '数据领域', values: items.map(d => d.domain || '-'), isHighlight: true },
      ],
    }
  } catch(e) { ElMessage.error('对比分析失败') }
  finally { comparing.value = false }
}
</script>

<style scoped>
.page-layout{ padding:28px; min-height:100%; display:flex; flex-direction:column; gap:20px; background:#f0f4f8 }
.pg-header{ display:flex; align-items:flex-start; justify-content:space-between; margin-bottom:16px }
.pg-title{ font-size:20px; font-weight:700; background:linear-gradient(135deg,#06b6d4,#8b5cf6); -webkit-background-clip:text; -webkit-text-fill-color:transparent }
.pg-desc{ font-size:13px; color:#64748b; margin-top:2px }
.pg-actions{ display:flex; align-items:center; gap:8px }
.last-update{ font-size:12px; color:#94a3b8 }
.stat-row{ margin-bottom:0 }
.stat-card{ display:flex; align-items:center; gap:16px; padding:16px; border-radius:12px; transition:transform .2s,box-shadow .2s }
.stat-card.clickable{ cursor:pointer }
.stat-card.clickable:hover{ transform:translateY(-3px); box-shadow:0 8px 24px rgba(0,0,0,.08) }
.stat-active{ box-shadow:0 0 0 2px #06b6d4 !important }
.stat-icon{ width:48px; height:48px; border-radius:12px; display:flex; align-items:center; justify-content:center; color:#fff; flex-shrink:0 }
.stat-number{ font-size:22px; font-weight:700; color:#0f172a }
.stat-label{ font-size:13px; color:#64748b; margin-top:2px }
.quick-card{ border-radius:12px }
.quick-actions{ display:flex; gap:12px; flex-wrap:wrap }
.section-title{ display:flex; align-items:center; gap:8px; font-size:16px; font-weight:600; color:#0f172a; margin:0 }
.ds-col{ margin-bottom:16px }
.ds-card{ border-radius:12px; cursor:pointer; transition:transform .2s,box-shadow .2s }
.ds-card:hover{ transform:translateY(-3px); box-shadow:0 8px 24px rgba(0,0,0,.08) }
.ds-card-header{ display:flex; align-items:center; gap:8px; margin-bottom:12px }
.ds-name{ font-weight:600; color:#0f172a; overflow:hidden; text-overflow:ellipsis; white-space:nowrap }
.ds-card-body{ display:grid; grid-template-columns:1fr 1fr; gap:6px; margin-bottom:12px }
.ds-stat{ display:flex; flex-direction:column }
.ds-label{ font-size:11px; color:#94a3b8 }
.ds-actions{ display:flex; gap:8px; border-top:1px solid #e5e7eb; padding-top:10px }
.drawer-body{ height:100%; display:flex; flex-direction:column; gap:16px }
.drawer-toolbar{ display:flex; gap:10px; align-items:center; flex-wrap:wrap }
.drawer-pagination{ display:flex; justify-content:center; padding:16px 0 }
.upload-area{ margin-bottom:16px }
.upload-text{ font-size:14px; color:#64748b }
.upload-text em{ color:#06b6d4; font-style:normal; font-weight:600 }
.upload-tip{ font-size:12px; color:#94a3b8 }
.upload-status{ margin-top:12px }
.upload-file{ display:flex; align-items:center; gap:8px; padding:8px 12px; background:#f8fafc; border-radius:8px; margin-bottom:6px; font-size:13px }
.select-hint{ font-size:12px; color:#64748b; margin-top:4px }
.compare-result{ animation:fadeIn .3s ease }
.cp-card{ margin-bottom:12px }
.cp-stats{ display:grid; grid-template-columns:1fr 1fr; gap:6px }
.cp-item{ text-align:center; padding:6px; background:#f8fafc; border-radius:6px }
.cp-lbl{ display:block; font-size:11px; color:#64748b }
.cp-val{ display:block; font-size:14px; font-weight:600; color:#0f172a; margin-top:2px }
.cp-diff{ margin-top:12px }
.highlight{ font-weight:600; color:#06b6d4 }
.fade-in{ animation:fadeIn .3s ease }
@keyframes fadeIn{ from{opacity:0;transform:translateY(8px)} to{opacity:1;transform:translateY(0)} }
</style>
