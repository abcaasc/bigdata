<template>
  <div class="page-layout">
    <header class="pg-header">
      <div>
        <h1 class="pg-title">用户管理</h1>
        <p class="pg-desc">查看和管理系统用户信息</p>
      </div>
    </header>

    <section class="toolbar">
      <div class="toolbar-left">
        <el-input v-model="searchKeyword" placeholder="搜索用户名 / 昵称" clearable style="width:240px" @keyup.enter="handleSearch" @clear="handleSearch">
          <template #prefix><el-icon><Search /></el-icon></template>
        </el-input>
        <el-button type="primary" @click="handleSearch">搜索</el-button>
      </div>
      <div class="toolbar-right">
        <el-button plain @click="handleAdd">新增用户</el-button>
      </div>
    </section>

    <section class="table-wrap">
      <el-table :data="userList" stripe v-loading="loading" style="width:100%" max-height="520">
        <el-table-column prop="id" label="ID" width="60" align="center" />
        <el-table-column prop="username" label="用户名" width="120" />
        <el-table-column prop="nickname" label="昵称" width="110" />
        <el-table-column prop="email" label="邮箱" min-width="170" />
        <el-table-column prop="phone" label="手机号" width="130" />
        <el-table-column prop="gender" label="性别" width="55" align="center" />
        <el-table-column prop="age" label="年龄" width="55" align="center" />
        <el-table-column prop="city" label="城市" width="80" />
        <el-table-column prop="level" label="等级" width="75" align="center">
          <template #default="{ row }"><el-tag :type="tagType(row.level)" size="small">{{ row.level }}</el-tag></template>
        </el-table-column>
        <el-table-column prop="status" label="状态" width="65" align="center">
          <template #default="{ row }"><el-tag :type="row.status==='正常'?'success':'danger'" size="small">{{ row.status }}</el-tag></template>
        </el-table-column>
        <el-table-column label="操作" width="160" align="center" fixed="right">
          <template #default="{ row }">
            <el-button size="small" link @click="handleView(row)">查看</el-button>
            <el-button size="small" type="warning" link @click="handleEdit(row)">编辑</el-button>
            <el-button size="small" type="danger" link @click="handleDelete(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
      <div class="pagination">
        <el-pagination v-model:current-page="page" v-model:page-size="pageSize" :page-sizes="[10,20,50]" :total="total" layout="total, sizes, prev, pager, next, jumper" @size-change="load" @current-change="load" />
      </div>
    </section>

    <el-drawer v-model="drawer" :title="drawerTitle" size="380px" direction="rtl">
      <div class="detail" v-if="currentUser">
        <div class="detail-avatar"><el-icon :size="48" color="var(--cyan-400)"><UserFilled /></el-icon></div>
        <div class="detail-grid">
          <div class="detail-row"><span class="dl">用户名</span><span class="dv">{{ currentUser.username }}</span></div>
          <div class="detail-row"><span class="dl">昵称</span><span class="dv">{{ currentUser.nickname }}</span></div>
          <div class="detail-row"><span class="dl">邮箱</span><span class="dv">{{ currentUser.email }}</span></div>
          <div class="detail-row"><span class="dl">手机号</span><span class="dv">{{ currentUser.phone }}</span></div>
          <div class="detail-row"><span class="dl">性别</span><span class="dv">{{ currentUser.gender }}</span></div>
          <div class="detail-row"><span class="dl">年龄</span><span class="dv">{{ currentUser.age }}</span></div>
          <div class="detail-row"><span class="dl">城市</span><span class="dv">{{ currentUser.city }}</span></div>
          <div class="detail-row"><span class="dl">等级</span><span class="dv"><el-tag :type="tagType(currentUser.level)" size="small">{{ currentUser.level }}</el-tag></span></div>
          <div class="detail-row"><span class="dl">注册时间</span><span class="dv">{{ currentUser.register_date }}</span></div>
          <div class="detail-row"><span class="dl">状态</span><span class="dv"><el-tag :type="currentUser.status==='正常'?'success':'danger'" size="small">{{ currentUser.status }}</el-tag></span></div>
        </div>
      </div>
    </el-drawer>
  </div>
</template>

<script setup>
import { ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { getUsers } from '@/api'
import { usePageData } from '@/composables/usePageData'

const route = useRoute()
const searchKeyword = ref('')
const page = ref(1)
const pageSize = ref(10)
const total = ref(0)
const drawer = ref(false)
const drawerTitle = ref('')
const currentUser = ref(null)

function tagType(l) { return { '普通':'info','白银':'','黄金':'warning','钻石':'danger','至尊':'success' }[l] || 'info' }

const { data: userList, loading, refetch } = usePageData(
  async () => {
    const res = await getUsers({ page: page.value, pageSize: pageSize.value, keyword: searchKeyword.value })
    total.value = res.data.count
    return res.data.results
  },
  { staleTime: 0, immediate: false, initialValue: [] }
)

function load() { refetch() }

function handleSearch() { page.value = 1; refetch() }
function handleView(r) { currentUser.value = r; drawerTitle.value = `用户详情 · ${r.username}`; drawer.value = true }
function handleEdit(r) { ElMessage.info(`编辑 ${r.username}（功能开发中）`) }
function handleDelete(r) {
  ElMessageBox.confirm(`确定删除用户 "${r.username}"？`, '确认', { confirmButtonText: '确定', cancelButtonText: '取消', type: 'warning' })
    .then(() => { ElMessage.success('已删除'); refetch() })
    .catch(() => {})
}
function handleAdd() { ElMessage.info('新增功能开发中') }

// 路由激活时自动加载
watch(() => route.path, () => refetch(), { immediate: true })
</script>

<style scoped>
@import './page-shared.css';
.toolbar { display: flex; justify-content: space-between; align-items: center; padding: 14px 18px; background: var(--bg-card); backdrop-filter: blur(16px); border: 1px solid var(--border-default); border-radius: var(--card-radius); margin-bottom: 16px; flex-shrink: 0; }
.toolbar-left { display: flex; gap: 10px; align-items: center; }
.toolbar-right { display: flex; gap: 8px; }
.table-wrap { flex: 1; background: var(--bg-card); backdrop-filter: blur(16px); border: 1px solid var(--border-default); border-radius: var(--card-radius); padding: 16px; display: flex; flex-direction: column; min-height: 0; }
.pagination { display: flex; justify-content: flex-end; padding-top: 16px; flex-shrink: 0; }
.detail { padding: 24px; }
.detail-avatar { display: flex; justify-content: center; margin-bottom: 28px; }
.detail-grid { display: flex; flex-direction: column; gap: 14px; }
.detail-row { display: flex; align-items: center; padding: 8px 0; border-bottom: 1px solid var(--border-subtle); }
.dl { width: 80px; color: var(--text-tertiary); font-size: var(--font-size-sm); flex-shrink: 0; }
.dv { color: var(--text-primary); font-size: var(--font-size-base); }
</style>
