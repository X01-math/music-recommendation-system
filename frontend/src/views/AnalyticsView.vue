<script setup>
import { onBeforeUnmount, onMounted, ref } from 'vue'
import * as echarts from 'echarts'

import { apiClient } from '../api/client'

const totals = ref({})
const genreRef = ref()
const yearRef = ref()
const artistRef = ref()
const charts = []

function initChart(element, option) {
  const chart = echarts.init(element)
  chart.setOption(option)
  charts.push(chart)
}

function resizeAll() {
  charts.forEach((chart) => chart.resize())
}

const statItems = ref([])

onMounted(async () => {
  const { data } = await apiClient.get('/analytics/overview')
  totals.value = data.totals
  statItems.value = [
    { label: '歌曲', value: data.totals.songs },
    { label: '歌手', value: data.totals.artists },
    { label: '专辑', value: data.totals.albums },
    { label: '标签', value: data.totals.tags },
    { label: '用户', value: data.totals.users },
    { label: '行为', value: data.totals.behaviors },
  ]

  initChart(genreRef.value, {
    tooltip: { trigger: 'item' },
    legend: { bottom: 0, textStyle: { fontSize: 12 } },
    series: [
      {
        type: 'pie',
        radius: ['42%', '68%'],
        itemStyle: { borderColor: '#fff', borderWidth: 2 },
        label: { formatter: '{b}\n{d}%', fontSize: 11 },
        data: data.genres.map((item) => ({ name: item.name, value: item.count })),
      },
    ],
  })

  initChart(yearRef.value, {
    tooltip: { trigger: 'axis' },
    grid: { left: 48, right: 20, top: 24, bottom: 36 },
    xAxis: {
      type: 'category',
      data: data.years.map((item) => item.year),
      axisLabel: { interval: 4, fontSize: 11 },
    },
    yAxis: { type: 'value', splitLine: { lineStyle: { color: '#eef0f4' } } },
    series: [
      {
        type: 'bar',
        data: data.years.map((item) => item.count),
        itemStyle: { color: '#0fdc78', borderRadius: [4, 4, 0, 0] },
        barMaxWidth: 14,
      },
    ],
  })

  initChart(artistRef.value, {
    tooltip: { trigger: 'axis' },
    grid: { left: 110, right: 24, top: 16, bottom: 24 },
    xAxis: { type: 'value', splitLine: { lineStyle: { color: '#eef0f4' } } },
    yAxis: {
      type: 'category',
      data: data.top_artists.map((item) => item.name).reverse(),
      axisLabel: { fontSize: 11 },
    },
    series: [
      {
        type: 'bar',
        data: data.top_artists.map((item) => item.count).reverse(),
        itemStyle: { color: '#5b8ff9', borderRadius: [0, 4, 4, 0] },
        barMaxWidth: 16,
      },
    ],
  })

  window.addEventListener('resize', resizeAll)
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', resizeAll)
  charts.forEach((chart) => chart.dispose())
})
</script>

<template>
  <section>
    <h1 class="page-title">统计分析</h1>
    <p class="page-desc">曲库规模、流派构成、发行年代与歌手作品分布。</p>

    <div class="stats">
      <div v-for="item in statItems" :key="item.label" class="stat">
        <div class="stat-value">{{ item.value }}</div>
        <div class="stat-label">{{ item.label }}</div>
      </div>
    </div>

    <el-row :gutter="16">
      <el-col :span="10">
        <el-card shadow="never" class="chart-card">
          <template #header>流派分布</template>
          <div ref="genreRef" class="chart" />
        </el-card>
      </el-col>
      <el-col :span="14">
        <el-card shadow="never" class="chart-card">
          <template #header>发行年代分布</template>
          <div ref="yearRef" class="chart" />
        </el-card>
      </el-col>
    </el-row>

    <el-card shadow="never" class="chart-card">
      <template #header>歌手作品数 Top 10</template>
      <div ref="artistRef" class="chart chart-wide" />
    </el-card>
  </section>
</template>

<style scoped>
.stats {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(120px, 1fr));
  gap: 12px;
  margin-bottom: 20px;
}

.stat {
  padding: 16px;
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

.chart-card {
  margin-bottom: 16px;
}

.chart {
  width: 100%;
  height: 300px;
}

.chart-wide {
  height: 340px;
}
</style>
