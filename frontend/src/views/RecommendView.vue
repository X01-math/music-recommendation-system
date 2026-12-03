<script setup>
import { computed, onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'

import { apiClient } from '../api/client'
import { useAuthStore } from '../stores/auth'

const auth = useAuthStore()
const items = ref([])
const strategy = ref('itemcf')
const tags = ref([])
const loading = ref(false)
const acting = ref('')

const isColdStart = computed(() => strategy.value === 'cold_start')

const ACTION_LABELS = { play: '已记录播放', favorite: '已加入收藏', skip: '已记录跳过' }

function formatDuration(seconds) {
  if (!seconds) return ''
  return `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, '0')}`
}

async function load() {
  loading.value = true
  try {
    const { data } = await apiClient.get(`/recommendations/${auth.user.id}`, {
      params: { limit: 9 },
    })
    items.value = data.items
    strategy.value = data.strategy
    tags.value = data.interest_tags || []
  } finally {
    loading.value = false
  }
}

async function act(item, action) {
  acting.value = `${item.song_id}:${action}`
  try {
    await apiClient.post('/behaviors', {
      song_id: item.song_id,
      action,
      play_seconds: action === 'play' ? item.duration_sec || 0 : 0,
    })
    ElMessage.success(ACTION_LABELS[action])
    await load()
  } catch {
    ElMessage.error('操作失败，请稍后再试')
  } finally {
    acting.value = ''
  }
}

onMounted(load)
</script>

<template>
  <section>
    <h1 class="page-title">为你推荐</h1>
    <p class="page-desc">
      基于协同过滤计算歌曲相似度，结合你的听歌行为生成推荐；收藏、播放、跳过会立即影响下次推荐。
    </p>

    <div class="toolbar">
      <div class="tags">
        <span class="tags-label">你的兴趣：</span>
        <el-tag v-for="tag in tags" :key="tag" size="small" type="info">{{ tag }}</el-tag>
        <span v-if="!tags.length" class="tags-empty">尚未设置兴趣标签</span>
      </div>
      <el-button type="primary" :loading="loading" @click="load">刷新推荐</el-button>
    </div>

    <el-alert
      v-if="isColdStart"
      type="info"
      show-icon
      :closable="false"
      title="暂无听歌行为，当前按兴趣标签推荐。收藏或播放几首后会自动切换到协同过滤。"
      class="notice"
    />

    <div v-loading="loading" class="grid">
      <el-card v-for="item in items" :key="item.song_id" shadow="never" class="song-card">
        <div class="song-main">
          <img v-if="item.cover_url" :src="item.cover_url" class="cover" alt="封面" />
          <div v-else class="cover cover-placeholder">♪</div>
          <div class="song-info">
            <div class="song-title" :title="item.title">{{ item.title }}</div>
            <div class="song-artist">{{ item.artist }}</div>
            <div class="song-meta">
              <span v-if="item.duration_sec">{{ formatDuration(item.duration_sec) }}</span>
              <span v-if="item.tags?.length">{{ item.tags.slice(0, 2).join(' · ') }}</span>
            </div>
          </div>
        </div>

        <div class="song-footer">
          <span class="reason">{{ item.reason }}</span>
          <span class="score">{{ item.score.toFixed(1) }}</span>
        </div>

        <div class="song-actions">
          <el-button
            size="small"
            :loading="acting === `${item.song_id}:play`"
            @click="act(item, 'play')"
          >
            播放
          </el-button>
          <el-button
            size="small"
            type="primary"
            plain
            :loading="acting === `${item.song_id}:favorite`"
            @click="act(item, 'favorite')"
          >
            收藏
          </el-button>
          <el-button
            size="small"
            text
            :loading="acting === `${item.song_id}:skip`"
            @click="act(item, 'skip')"
          >
            跳过
          </el-button>
        </div>
      </el-card>
    </div>

    <el-empty v-if="!loading && !items.length" description="暂无推荐结果，先去曲库收藏几首吧" />
  </section>
</template>

<style scoped>
.toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 16px;
}

.tags {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 6px;
}

.tags-label {
  font-size: 13px;
  color: var(--text-muted);
}

.tags-empty {
  font-size: 13px;
  color: var(--text-muted);
}

.notice {
  margin-bottom: 16px;
}

.grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
  gap: 16px;
  min-height: 120px;
}

.song-main {
  display: flex;
  gap: 12px;
}

.cover {
  width: 64px;
  height: 64px;
  border-radius: 8px;
  object-fit: cover;
  flex-shrink: 0;
}

.cover-placeholder {
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--surface-muted);
  color: var(--text-muted);
  font-size: 24px;
}

.song-info {
  min-width: 0;
  flex: 1;
}

.song-title {
  font-size: 15px;
  font-weight: 600;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.song-artist {
  margin-top: 4px;
  font-size: 13px;
  color: var(--text-muted);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.song-meta {
  display: flex;
  gap: 8px;
  margin-top: 6px;
  font-size: 12px;
  color: var(--text-muted);
}

.song-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-top: 12px;
  padding-top: 10px;
  border-top: 1px solid var(--border);
  font-size: 12px;
}

.reason {
  color: var(--text-muted);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.score {
  color: var(--brand-text);
  font-weight: 600;
  flex-shrink: 0;
  margin-left: 8px;
}

.song-actions {
  display: flex;
  gap: 8px;
  margin-top: 12px;
}
</style>
