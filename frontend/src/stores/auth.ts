import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { api } from '@/services/api'
import type { AdminUser } from '@/types'

const TOKEN_KEY = 'admin_token'

export const useAuthStore = defineStore('auth', () => {
  const token = ref<string | null>(localStorage.getItem(TOKEN_KEY))
  const admin = ref<AdminUser | null>(null)
  const loading = ref(false)
  const error = ref<string | null>(null)

  const isAuthenticated = computed(() => !!token.value)

  function setToken(value: string | null) {
    token.value = value
    if (value) {
      localStorage.setItem(TOKEN_KEY, value)
    } else {
      localStorage.removeItem(TOKEN_KEY)
    }
  }

  async function login(email: string, password: string) {
    loading.value = true
    error.value = null
    try {
      const res = await api.login(email, password)
      setToken(res.access_token)
      admin.value = res.admin
    } catch (e) {
      error.value = e instanceof Error ? e.message : 'Login failed'
      throw e
    } finally {
      loading.value = false
    }
  }

  async function fetchMe() {
    if (!token.value) return
    try {
      const res = await api.getMe()
      admin.value = res.admin
    } catch {
      logout()
    }
  }

  function logout() {
    setToken(null)
    admin.value = null
  }

  if (token.value) {
    fetchMe()
  }

  return {
    token,
    admin,
    loading,
    error,
    isAuthenticated,
    login,
    fetchMe,
    logout,
  }
})

export function getAdminToken(): string | null {
  return localStorage.getItem(TOKEN_KEY)
}
