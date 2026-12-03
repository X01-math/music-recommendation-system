<script setup>
import { computed } from 'vue'
import { RouterLink, RouterView, useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'

import { useAuthStore } from '../stores/auth'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()

const navItems = computed(() => {
  const items = [
    { name: 'home', label: '首页', path: '/' },
    { name: 'recommend', label: '推荐', path: '/recommend' },
    { name: 'songs', label: '曲库', path: '/songs' },
    { name: 'playlists', label: '歌单', path: '/playlists' },
    { name: 'analytics', label: '统计', path: '/analytics' },
    { name: 'profile', label: '个人中心', path: '/profile' },
  ]
  if (auth.user?.role === 'admin') {
    items.push({ name: 'admin', label: '后台管理', path: '/admin' })
  }
  return items
})

function logout() {
  auth.logout()
  ElMessage.success('已退出登录')
  router.push('/login')
}
</script>

<template>
  <div class="layout">
    <header class="layout-header">
      <RouterLink to="/" class="brand">MusicRec</RouterLink>
      <nav class="nav">
        <RouterLink
          v-for="item in navItems"
          :key="item.name"
          :to="item.path"
          class="nav-link"
          :class="{ active: route.name === item.name }"
        >
          {{ item.label }}
        </RouterLink>
      </nav>

      <div class="user-area">
        <template v-if="auth.isLoggedIn">
          <RouterLink to="/profile" class="user-name">{{ auth.displayName }}</RouterLink>
          <el-button link type="primary" @click="logout">退出</el-button>
        </template>
        <el-button v-else link type="primary" @click="router.push('/login')">登录</el-button>
      </div>
    </header>

    <main class="layout-main">
      <RouterView />
    </main>
  </div>
</template>

<style scoped>
.layout {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
}

.layout-header {
  display: flex;
  align-items: center;
  gap: 32px;
  height: 60px;
  padding: 0 32px;
  border-bottom: 1px solid var(--border);
  background: var(--surface);
}

.brand {
  font-size: 18px;
  font-weight: 600;
  color: var(--brand-text);
  text-decoration: none;
}

.nav {
  display: flex;
  gap: 24px;
}

.nav-link {
  color: var(--text-muted);
  text-decoration: none;
  font-size: 14px;
  padding: 4px 0;
  border-bottom: 2px solid transparent;
}

.nav-link.active {
  color: var(--text);
  border-bottom-color: var(--brand);
}

.user-area {
  margin-left: auto;
  display: flex;
  align-items: center;
  gap: 12px;
}

.user-name {
  font-size: 14px;
  color: var(--text);
  text-decoration: none;
}

.layout-main {
  flex: 1;
  padding: 32px;
}
</style>
