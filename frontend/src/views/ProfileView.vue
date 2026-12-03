<script setup>
import { computed, onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'

import { apiClient } from '../api/client'
import { useAuthStore } from '../stores/auth'

const auth = useAuthStore()
const tags = ref([])
const selected = ref([])
const summary = ref({ counts: { play: 0, favorite: 0, skip: 0 }, total: 0 })
const favorites = ref([])
const loading = ref(false)
const saving = ref(false)

const tagOptions = computed(() => tags.value.map((tag) => tag.name))

const statItems = computed(() => [
  { label: '播放', value: summary.value.counts.play || 0 },
  { label: '收藏', value: summary.value.counts.favorite || 0 },
  { label: '跳过', value: summary.value.counts.skip || 0 },
])

async function load() {
  loading.value = true
  try {
    const [tagRes, summaryRes, favoriteRes] = await Promise.all([
      apiClient.get('/tags'),
      apiClient.get('/behaviors/summary'),
      apiClient.get('/behaviors/favorites', { params: { limit: 12 } }),
    ])
    tags.value = tagRes.data.items
    summary.value = summaryRes.data
    favorites.value = favoriteRes.data.items
    selected.value = [...(auth.user?.interest_tags || [])]
  } finally {
    loading.value = false
  }
}

async function save() {
  saving.value = true
  try {
    const { data } = await apiClient.put('/auth/me', { interest_tags: selected.value })
    auth.persist(auth.token, data)
    ElMessage.success('兴趣标签已更新')
  } catch {
    ElMessage.error('保存失败')
  } finally {
    saving.value = false
  }
}

onMounted(load)
</script>

<template>
  <section v-loading="loading">
    <h1 class="page-title">个人中心</h1>
    <p class="page-desc">维护兴趣标签，查看听歌反馈与收藏。</p>

    <el-row :gutter="16">
      <el-col :span="12">
        <el-card shadow="never" class="panel">
          <template #header>基本信息</template>
          <div class="info-line"><span>用户名</span><strong>{{ auth.user?.username }}</strong></div>
          <div class="info-line"><span>昵称</span><strong>{{ auth.user?.nickname || '-' }}</strong></div>
          <div class="info-line"><span>角色</span><strong>{{ auth.user?.role === 'admin' ? '管理员' : '普通用户' }}</strong></div>
        </el-card>
      </el-col>
      <el-col :span="12">
        <el-card shadow="never" class="panel">
          <template #header>行为统计</template>
          <div class="stats">
            <div v-for="stat in statItems" :key="stat.label" class="stat">
              <div class="stat-value">{{ stat.value }}</div>
              <div class="stat-label">{{ stat.label }}</div>
            </div>
            <div class="stat">
              <div class="stat-value">{{ summary.total }}</div>
              <div class="stat-label">总计</div>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <el-card shadow="never" class="panel">
      <template #header>
        <div class="panel-header">
          <span>兴趣标签</span>
          <el-button type="primary" size="small" :loading="saving" @click="save">保存</el-button>
        </div>
      </template>
      <el-select v-model="selected" multiple filterable placeholder="选择你喜欢的风格、心情" class="tag-select">
        <el-option v-for="name in tagOptions" :key="name" :label="name" :value="name" />
      </el-select>
      <p class="hint">标签用于冷启动推荐，设置后回到推荐页刷新即可看到变化。</p>
    </el-card>

    <el-card shadow="never" class="panel">
      <template #header>我的收藏</template>
      <div v-if="favorites.length" class="favorite-grid">
        <div v-for="item in favorites" :key="item.song_id" class="favorite-item">
          <img v-if="item.cover_url" :src="item.cover_url" class="cover" alt="封面" />
          <div v-else class="cover cover-placeholder">♪</div>
          <div class="favorite-info">
            <div class="favorite-title">{{ item.title }}</div>
            <div class="favorite-artist">{{ item.artist }}</div>
          </div>
        </div>
      </div>
      <el-empty v-else description="还没有收藏，去推荐页试试" />
    </el-card>
  </section>
</template>

<style scoped>
.panel {
  margin-bottom: 16px;
}

.panel-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.info-line {
  display: flex;
  justify-content: space-between;
  padding: 8px 0;
  font-size: 14px;
  border-bottom: 1px dashed var(--border);
}

.info-line:last-child {
  border-bottom: none;
}

.stats {
  display: flex;
  gap: 12px;
}

.stat {
  flex: 1;
  text-align: center;
  padding: 12px 0;
  background: var(--surface-muted);
  border-radius: 10px;
}

.stat-value {
  font-size: 22px;
  font-weight: 600;
  color: var(--brand-text);
}

.stat-label {
  margin-top: 4px;
  font-size: 12px;
  color: var(--text-muted);
}

.tag-select {
  width: 100%;
}

.hint {
  margin-top: 10px;
  font-size: 12px;
  color: var(--text-muted);
}

.favorite-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
  gap: 12px;
}

.favorite-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px;
  border: 1px solid var(--border);
  border-radius: 10px;
}

.cover {
  width: 44px;
  height: 44px;
  border-radius: 6px;
  object-fit: cover;
  flex-shrink: 0;
}

.cover-placeholder {
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--surface-muted);
  color: var(--text-muted);
}

.favorite-info {
  min-width: 0;
}

.favorite-title {
  font-size: 14px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.favorite-artist {
  font-size: 12px;
  color: var(--text-muted);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
</style>
