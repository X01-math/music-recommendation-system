<script setup>
import { computed, onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'

import { apiClient } from '../api/client'
import { useAuthStore } from '../stores/auth'

const auth = useAuthStore()
const isAdmin = computed(() => auth.user?.role === 'admin')

const activeTab = ref('overview')
const overview = ref({})
const users = ref([])
const userTotal = ref(0)
const userPage = ref(1)
const userPageSize = 10
const keyword = ref('')
const loadingUsers = ref(false)

const logs = ref([])
const logTotal = ref(0)
const logPage = ref(1)
const logPageSize = 15
const loadingLogs = ref(false)

const uploading = ref(false)
const importResult = ref(null)

const overviewItems = computed(() => [
  { label: '用户总数', value: overview.value.users ?? 0 },
  { label: '管理员', value: overview.value.admins ?? 0 },
  { label: '歌曲', value: overview.value.songs ?? 0 },
  { label: '行为记录', value: overview.value.behaviors ?? 0 },
  { label: '歌单', value: overview.value.playlists ?? 0 },
  { label: '操作日志', value: overview.value.logs ?? 0 },
])

function formatTime(value) {
  return value ? value.replace('T', ' ').slice(0, 19) : '-'
}

async function loadOverview() {
  const { data } = await apiClient.get('/admin/overview')
  overview.value = data
}

async function loadUsers() {
  loadingUsers.value = true
  try {
    const { data } = await apiClient.get('/admin/users', {
      params: { keyword: keyword.value, page: userPage.value, page_size: userPageSize },
    })
    users.value = data.items
    userTotal.value = data.total
  } finally {
    loadingUsers.value = false
  }
}

async function toggleActive(user) {
  const { data } = await apiClient.patch(`/admin/users/${user.id}`, {
    is_active: !user.is_active,
  })
  user.is_active = data.is_active
  ElMessage.success(user.is_active ? '已启用' : '已禁用')
}

async function toggleRole(user) {
  const nextRole = user.role === 'admin' ? 'user' : 'admin'
  const { data } = await apiClient.patch(`/admin/users/${user.id}`, { role: nextRole })
  user.role = data.role
  ElMessage.success(`已设为${data.role === 'admin' ? '管理员' : '普通用户'}`)
}

async function loadLogs() {
  loadingLogs.value = true
  try {
    const { data } = await apiClient.get('/admin/logs', {
      params: { page: logPage.value, page_size: logPageSize },
    })
    logs.value = data.items
    logTotal.value = data.total
  } finally {
    loadingLogs.value = false
  }
}

async function upload(request) {
  const formData = new FormData()
  formData.append('file', request.file)
  uploading.value = true
  try {
    const { data } = await apiClient.post('/admin/import/songs', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
      timeout: 120000,
    })
    importResult.value = data
    ElMessage.success(`导入完成：成功 ${data.imported} 条`)
    await Promise.all([loadOverview(), loadLogs()])
  } catch (error) {
    ElMessage.error(error.response?.data?.detail || '导入失败')
  } finally {
    uploading.value = false
  }
}

onMounted(() => {
  if (!isAdmin.value) return
  loadOverview()
  loadUsers()
  loadLogs()
})
</script>

<template>
  <el-result
    v-if="!isAdmin"
    icon="warning"
    title="无访问权限"
    sub-title="后台管理仅对管理员开放，请使用管理员账号登录"
  />

  <section v-else>
    <h1 class="page-title">后台管理</h1>
    <p class="page-desc">数据概览、用户管理、操作日志与曲库导入。</p>

    <el-tabs v-model="activeTab">
      <el-tab-pane label="数据概览" name="overview">
        <div class="stats">
          <div v-for="item in overviewItems" :key="item.label" class="stat">
            <div class="stat-value">{{ item.value }}</div>
            <div class="stat-label">{{ item.label }}</div>
          </div>
        </div>
      </el-tab-pane>

      <el-tab-pane label="用户管理" name="users">
        <div class="toolbar">
          <el-input
            v-model="keyword"
            placeholder="搜索用户名或昵称"
            class="search-input"
            clearable
            @keyup.enter="((userPage = 1), loadUsers())"
          />
          <el-button type="primary" @click="((userPage = 1), loadUsers())">搜索</el-button>
        </div>

        <el-table v-loading="loadingUsers" :data="users" stripe>
          <el-table-column prop="id" label="ID" width="70" />
          <el-table-column prop="username" label="用户名" min-width="120" />
          <el-table-column prop="nickname" label="昵称" min-width="120" />
          <el-table-column label="角色" width="100">
            <template #default="{ row }">
              <el-tag :type="row.role === 'admin' ? 'danger' : 'info'" size="small">
                {{ row.role === 'admin' ? '管理员' : '用户' }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column label="状态" width="90">
            <template #default="{ row }">
              <el-tag :type="row.is_active ? 'success' : 'info'" size="small">
                {{ row.is_active ? '正常' : '已禁用' }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column label="操作" width="200">
            <template #default="{ row }">
              <template v-if="row.id !== auth.user?.id">
                <el-button link type="primary" size="small" @click="toggleActive(row)">
                  {{ row.is_active ? '禁用' : '启用' }}
                </el-button>
                <el-button link type="warning" size="small" @click="toggleRole(row)">
                  {{ row.role === 'admin' ? '取消管理员' : '设为管理员' }}
                </el-button>
              </template>
              <span v-else class="self-tip">当前账号</span>
            </template>
          </el-table-column>
        </el-table>

        <el-pagination
          v-model:current-page="userPage"
          class="pager"
          layout="prev, pager, next, total"
          :total="userTotal"
          :page-size="userPageSize"
          @current-change="loadUsers"
        />
      </el-tab-pane>

      <el-tab-pane label="操作日志" name="logs">
        <el-table v-loading="loadingLogs" :data="logs" stripe>
          <el-table-column prop="id" label="ID" width="80" />
          <el-table-column prop="username" label="操作人" width="120" />
          <el-table-column prop="action" label="操作" width="140" />
          <el-table-column prop="detail" label="详情" min-width="260" show-overflow-tooltip />
          <el-table-column label="时间" width="170">
            <template #default="{ row }">{{ formatTime(row.created_at) }}</template>
          </el-table-column>
        </el-table>

        <el-pagination
          v-model:current-page="logPage"
          class="pager"
          layout="prev, pager, next, total"
          :total="logTotal"
          :page-size="logPageSize"
          @current-change="loadLogs"
        />
      </el-tab-pane>

      <el-tab-pane label="曲库导入" name="import">
        <el-upload
          drag
          accept=".csv,.xlsx"
          :show-file-list="false"
          :http-request="upload"
          :disabled="uploading"
        >
          <div class="upload-area">
            <div class="upload-title">{{ uploading ? '正在导入…' : '点击或拖拽文件到此处' }}</div>
            <div class="upload-hint">支持 .csv / .xlsx，字段：歌名、歌手、专辑、时长、标签</div>
          </div>
        </el-upload>

        <el-descriptions v-if="importResult" :column="3" border class="result">
          <el-descriptions-item label="读取行数">{{ importResult.total_rows }}</el-descriptions-item>
          <el-descriptions-item label="成功导入">{{ importResult.imported }}</el-descriptions-item>
          <el-descriptions-item label="重复跳过">{{ importResult.skipped_duplicate }}</el-descriptions-item>
          <el-descriptions-item label="无效跳过">{{ importResult.skipped_invalid }}</el-descriptions-item>
          <el-descriptions-item label="新增歌手">{{ importResult.new_artists }}</el-descriptions-item>
          <el-descriptions-item label="新增专辑">{{ importResult.new_albums }}</el-descriptions-item>
          <el-descriptions-item label="新增标签">{{ importResult.new_tags }}</el-descriptions-item>
        </el-descriptions>

        <el-alert
          v-if="importResult?.errors?.length"
          type="warning"
          :closable="false"
          class="errors"
          :title="`有 ${importResult.errors.length} 行存在问题`"
        >
          <div v-for="error in importResult.errors.slice(0, 5)" :key="error" class="error-line">
            {{ error }}
          </div>
        </el-alert>
      </el-tab-pane>
    </el-tabs>
  </section>
</template>

<style scoped>
.stats {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(140px, 1fr));
  gap: 12px;
}

.stat {
  padding: 18px;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 12px;
  text-align: center;
}

.stat-value {
  font-size: 24px;
  font-weight: 600;
  color: var(--brand-text);
}

.stat-label {
  margin-top: 4px;
  font-size: 12px;
  color: var(--text-muted);
}

.toolbar {
  display: flex;
  gap: 12px;
  margin-bottom: 12px;
}

.search-input {
  width: 280px;
}

.pager {
  margin-top: 14px;
  justify-content: flex-end;
}

.self-tip {
  font-size: 12px;
  color: var(--text-muted);
}

.upload-area {
  padding: 28px 0;
}

.upload-title {
  font-size: 15px;
  color: var(--text);
}

.upload-hint {
  margin-top: 6px;
  font-size: 12px;
  color: var(--text-muted);
}

.result {
  margin-top: 16px;
}

.errors {
  margin-top: 12px;
}

.error-line {
  font-size: 12px;
}
</style>
