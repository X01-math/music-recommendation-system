<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'

import { apiClient } from '../api/client'

const playlists = ref([])
const tags = ref([])
const loading = ref(false)
const generating = ref(false)
const dialogVisible = ref(false)
const detail = ref(null)
const form = reactive({ title: '', tags: [], size: 20 })

const CATEGORY_LABELS = { mood: '心情', scene: '场景', genre: '风格' }

const tagGroups = computed(() =>
  ['mood', 'scene', 'genre'].map((category) => ({
    label: CATEGORY_LABELS[category],
    options: tags.value.filter((tag) => tag.category === category).map((tag) => tag.name),
  })),
)

function formatDuration(seconds) {
  if (!seconds) return ''
  return `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, '0')}`
}

async function load() {
  loading.value = true
  try {
    const [playlistRes, tagRes] = await Promise.all([
      apiClient.get('/playlists'),
      apiClient.get('/tags'),
    ])
    playlists.value = playlistRes.data.items
    tags.value = tagRes.data.items
  } finally {
    loading.value = false
  }
}

async function generate() {
  if (!form.tags.length) {
    ElMessage.warning('至少选择一个标签')
    return
  }
  generating.value = true
  try {
    const { data } = await apiClient.post('/playlists/generate', {
      tags: form.tags,
      size: form.size,
      title: form.title || undefined,
    })
    ElMessage.success(`已生成《${data.title}》，共 ${data.song_count} 首`)
    await load()
  } catch (error) {
    ElMessage.error(error.response?.data?.detail || '生成失败')
  } finally {
    generating.value = false
  }
}

async function openDetail(item) {
  const { data } = await apiClient.get(`/playlists/${item.id}`)
  detail.value = data
  dialogVisible.value = true
}

async function remove(item) {
  try {
    await ElMessageBox.confirm(`确定删除《${item.title}》吗？`, '删除歌单', { type: 'warning' })
  } catch {
    return
  }
  await apiClient.delete(`/playlists/${item.id}`)
  ElMessage.success('已删除')
  await load()
}

onMounted(load)
</script>

<template>
  <section v-loading="loading">
    <h1 class="page-title">歌单</h1>
    <p class="page-desc">按场景、心情或风格自动生成主题歌单。</p>

    <el-card shadow="never" class="generator">
      <template #header>生成歌单</template>
      <div class="form-row">
        <el-input v-model="form.title" placeholder="歌单名称（留空自动生成）" class="title-input" />
        <el-select v-model="form.tags" multiple filterable placeholder="选择标签" class="tag-select">
          <el-option-group v-for="group in tagGroups" :key="group.label" :label="group.label">
            <el-option v-for="name in group.options" :key="name" :label="name" :value="name" />
          </el-option-group>
        </el-select>
        <el-input-number v-model="form.size" :min="5" :max="50" :step="5" />
        <el-button type="primary" :loading="generating" @click="generate">生成</el-button>
      </div>
      <p class="hint">生成逻辑：命中标签越多的歌曲排名越靠前，再从高分候选中随机抽取，保证每次略有差异。</p>
    </el-card>

    <div class="playlist-grid">
      <el-card v-for="item in playlists" :key="item.id" shadow="never" class="playlist-card">
        <div class="playlist-title">{{ item.title }}</div>
        <div class="playlist-desc">{{ item.description }}</div>
        <div class="playlist-meta">
          <el-tag size="small" type="info">{{ item.song_count }} 首</el-tag>
          <el-button link type="primary" size="small" @click="openDetail(item)">查看</el-button>
          <el-button link type="danger" size="small" @click="remove(item)">删除</el-button>
        </div>
      </el-card>
    </div>

    <el-empty v-if="!playlists.length" description="还没有歌单，选择标签生成一个吧" />

    <el-dialog v-model="dialogVisible" :title="detail?.title" width="680px">
      <p class="dialog-desc">{{ detail?.description }}</p>
      <div v-for="song in detail?.items" :key="song.song_id" class="song-row">
        <span class="song-index">{{ song.position + 1 }}</span>
        <img v-if="song.cover_url" :src="song.cover_url" class="cover" alt="封面" />
        <div v-else class="cover cover-placeholder">♪</div>
        <div class="song-info">
          <div class="song-title">{{ song.title }}</div>
          <div class="song-artist">{{ song.artist }}</div>
        </div>
        <span class="song-tags">{{ song.tags.slice(0, 2).join(' · ') }}</span>
        <span class="song-duration">{{ formatDuration(song.duration_sec) }}</span>
      </div>
    </el-dialog>
  </section>
</template>

<style scoped>
.generator {
  margin-bottom: 20px;
}

.form-row {
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
}

.title-input {
  width: 240px;
}

.tag-select {
  flex: 1;
  min-width: 260px;
}

.hint {
  margin-top: 10px;
  font-size: 12px;
  color: var(--text-muted);
}

.playlist-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 16px;
}

.playlist-title {
  font-size: 15px;
  font-weight: 600;
}

.playlist-desc {
  margin-top: 6px;
  font-size: 12px;
  color: var(--text-muted);
  min-height: 32px;
}

.playlist-meta {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 10px;
}

.dialog-desc {
  margin: 0 0 12px;
  font-size: 13px;
  color: var(--text-muted);
}

.song-row {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px 0;
  border-bottom: 1px dashed var(--border);
}

.song-index {
  width: 20px;
  font-size: 12px;
  color: var(--text-muted);
  text-align: right;
}

.cover {
  width: 40px;
  height: 40px;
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

.song-info {
  flex: 1;
  min-width: 0;
}

.song-title {
  font-size: 14px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.song-artist {
  font-size: 12px;
  color: var(--text-muted);
}

.song-tags {
  font-size: 12px;
  color: var(--text-muted);
}

.song-duration {
  font-size: 12px;
  color: var(--text-muted);
  width: 40px;
  text-align: right;
}
</style>
