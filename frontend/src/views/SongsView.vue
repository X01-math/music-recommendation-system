<script setup>
import { onMounted, ref } from 'vue'
import { apiClient } from '../api/client'

const loading = ref(false)
const songs = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(10)
const keyword = ref('')
const tag = ref('')
const stats = ref({ songs: 0, artists: 0, albums: 0, tags: 0 })

const tagOptions = [
  '流行', '摇滚', '民谣', '电子', '说唱', '爵士', '古典', 'R&B',
  '治愈', '燃', '伤感', '轻快', '安静', '浪漫',
  '通勤', '学习', '运动', '睡前', '聚会', '工作',
]

function formatDuration(seconds) {
  if (!seconds) return '—'
  const minutes = Math.floor(seconds / 60)
  const rest = String(seconds % 60).padStart(2, '0')
  return `${minutes}:${rest}`
}

async function loadSongs() {
  loading.value = true
  try {
    const { data } = await apiClient.get('/songs', {
      params: {
        page: page.value,
        page_size: pageSize.value,
        keyword: keyword.value || undefined,
        tag: tag.value || undefined,
      },
    })
    songs.value = data.items
    total.value = data.total
  } finally {
    loading.value = false
  }
}

async function loadStats() {
  const { data } = await apiClient.get('/songs/stats')
  stats.value = data
}

function handleSearch() {
  page.value = 1
  loadSongs()
}

function handlePageChange(value) {
  page.value = value
  loadSongs()
}

onMounted(() => {
  loadSongs()
  loadStats()
})
</script>

<template>
  <section>
    <h1 class="page-title">曲库</h1>
    <p class="page-desc">歌曲、歌手、专辑与标签信息。</p>

    <el-row :gutter="16" class="stats">
      <el-col :span="6"><el-card shadow="never"><el-statistic title="歌曲" :value="stats.songs" /></el-card></el-col>
      <el-col :span="6"><el-card shadow="never"><el-statistic title="歌手" :value="stats.artists" /></el-card></el-col>
      <el-col :span="6"><el-card shadow="never"><el-statistic title="专辑" :value="stats.albums" /></el-card></el-col>
      <el-col :span="6"><el-card shadow="never"><el-statistic title="标签" :value="stats.tags" /></el-card></el-col>
    </el-row>

    <el-card shadow="never">
      <div class="toolbar">
        <el-input
          v-model="keyword"
          placeholder="搜索歌名"
          clearable
          class="search"
          @keyup.enter="handleSearch"
          @clear="handleSearch"
        />
        <el-select v-model="tag" placeholder="全部标签" clearable class="tag-select" @change="handleSearch">
          <el-option v-for="item in tagOptions" :key="item" :label="item" :value="item" />
        </el-select>
        <el-button type="primary" @click="handleSearch">查询</el-button>
      </div>

      <el-table v-loading="loading" :data="songs" stripe>
        <el-table-column prop="title" label="歌名" min-width="180" />
        <el-table-column prop="artist" label="歌手" min-width="120" />
        <el-table-column prop="album" label="专辑" min-width="150" />
        <el-table-column label="时长" width="90">
          <template #default="{ row }">{{ formatDuration(row.duration_sec) }}</template>
        </el-table-column>
        <el-table-column label="标签" min-width="220">
          <template #default="{ row }">
            <el-tag v-for="item in row.tags" :key="item" size="small" class="tag">{{ item }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="popularity" label="热度" width="90" />
        <el-table-column prop="release_date" label="发行日期" width="120" />
      </el-table>

      <div class="pager">
        <el-pagination
          background
          layout="total, prev, pager, next"
          :total="total"
          :page-size="pageSize"
          :current-page="page"
          @current-change="handlePageChange"
        />
      </div>
    </el-card>
  </section>
</template>

<style scoped>
.stats {
  margin-bottom: 16px;
}

.toolbar {
  display: flex;
  gap: 12px;
  margin-bottom: 16px;
}

.search {
  width: 240px;
}

.tag-select {
  width: 160px;
}

.tag {
  margin-right: 6px;
}

.pager {
  display: flex;
  justify-content: flex-end;
  margin-top: 16px;
}
</style>
