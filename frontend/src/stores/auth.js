import { defineStore } from 'pinia'

import { apiClient } from '../api/client'

const TOKEN_KEY = 'music_token'
const USER_KEY = 'music_user'

function readUser() {
  try {
    return JSON.parse(localStorage.getItem(USER_KEY) || 'null')
  } catch {
    return null
  }
}

export const useAuthStore = defineStore('auth', {
  state: () => ({
    token: localStorage.getItem(TOKEN_KEY) || '',
    user: readUser(),
  }),
  getters: {
    isLoggedIn: (state) => Boolean(state.token),
    displayName: (state) => state.user?.nickname || state.user?.username || '未登录',
    interestTags: (state) => state.user?.interest_tags || [],
  },
  actions: {
    persist(token, user) {
      this.token = token
      this.user = user
      localStorage.setItem(TOKEN_KEY, token)
      localStorage.setItem(USER_KEY, JSON.stringify(user))
    },
    async login(username, password) {
      const { data } = await apiClient.post('/auth/login', { username, password })
      this.persist(data.access_token, data.user)
    },
    async register(payload) {
      const { data } = await apiClient.post('/auth/register', payload)
      this.persist(data.access_token, data.user)
    },
    async refreshUser() {
      if (!this.token) return
      const { data } = await apiClient.get('/auth/me')
      this.persist(this.token, data)
    },
    logout() {
      this.token = ''
      this.user = null
      localStorage.removeItem(TOKEN_KEY)
      localStorage.removeItem(USER_KEY)
    },
  },
})
