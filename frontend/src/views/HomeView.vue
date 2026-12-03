<script setup>
import { onMounted, ref } from 'vue'
import { apiClient } from '../api/client'

const apiStatus = ref('检测中')
const dbStatus = ref('检测中')
const dbName = ref('')

async function checkEnvironment() {
  try {
    const { data } = await apiClient.get('/health')
    apiStatus.value = data.status === 'ok' ? '正常' : '异常'
  } catch {
    apiStatus.value = '未连接'
  }

  try {
    const { data } = await apiClient.get('/health/db')
    dbStatus.value = data.status === 'ok' ? '已连接' : '异常'
    dbName.value = data.database
  } catch {
    dbStatus.value = '未连接'
  }
}

onMounted(checkEnvironment)
</script>

<template>
  <section>
    <h1 class="page-title">个性化音乐推荐系统</h1>
    <p class="page-desc">基于协同过滤与标签画像，为每位用户生成推荐与主题歌单。</p>

    <el-row :gutter="16">
      <el-col :span="8">
        <el-card shadow="never">
          <div class="metric-label">后端服务</div>
          <div class="metric-value">{{ apiStatus }}</div>
        </el-card>
      </el-col>
      <el-col :span="8">
        <el-card shadow="never">
          <div class="metric-label">数据库</div>
          <div class="metric-value">{{ dbStatus }}</div>
        </el-card>
      </el-col>
      <el-col :span="8">
        <el-card shadow="never">
          <div class="metric-label">当前库名</div>
          <div class="metric-value">{{ dbName || '—' }}</div>
        </el-card>
      </el-col>
    </el-row>

    <el-card shadow="never" class="next-card">
      <template #header>下一步</template>
      <el-steps :active="1" align-center>
        <el-step title="项目骨架" description="前后端与数据库" />
        <el-step title="曲库数据" description="导入歌曲与标签" />
        <el-step title="行为数据" description="模拟听歌行为" />
        <el-step title="推荐算法" description="协同过滤与评估" />
      </el-steps>
    </el-card>
  </section>
</template>

<style scoped>
.metric-label {
  color: var(--text-muted);
  font-size: 13px;
  margin-bottom: 8px;
}

.metric-value {
  font-size: 18px;
  font-weight: 600;
}

.next-card {
  margin-top: 24px;
}
</style>
