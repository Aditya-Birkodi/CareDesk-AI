<script setup lang="ts">
import { ref } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const router = useRouter()
const route = useRoute()

const email = ref('admin@sdmhospital.com')
const password = ref('')

async function submit() {
  try {
    await auth.login(email.value, password.value)
    const redirect = (route.query.redirect as string) || '/admin/overview'
    router.push(redirect)
  } catch {
    /* error shown via auth.error */
  }
}
</script>

<template>
  <div class="login-page">
    <div class="login-card card">
      <div class="login-brand">
        <span class="logo">+</span>
        <div>
          <h1>Admin Login</h1>
          <p>SDM Hospital management portal</p>
        </div>
      </div>

      <div v-if="auth.error" class="error-banner">{{ auth.error }}</div>

      <form @submit.prevent="submit">
        <div class="form-group">
          <label>Email</label>
          <input v-model="email" type="email" required autocomplete="username" />
        </div>
        <div class="form-group">
          <label>Password</label>
          <input v-model="password" type="password" required autocomplete="current-password" />
        </div>
        <button class="btn btn-primary login-btn" type="submit" :disabled="auth.loading">
          {{ auth.loading ? 'Signing in…' : 'Sign in' }}
        </button>
      </form>

      <RouterLink to="/" class="back">← Back to public site</RouterLink>
    </div>
  </div>
</template>

<style scoped>
.login-page {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 24px;
  background: radial-gradient(ellipse at top, #1a2030 0%, #0f1419 70%);
}

.login-card {
  width: 100%;
  max-width: 400px;
}

.login-brand {
  display: flex;
  gap: 14px;
  align-items: center;
  margin-bottom: 28px;
}

.logo {
  width: 48px;
  height: 48px;
  border-radius: 12px;
  background: linear-gradient(135deg, var(--primary), #a78bfa);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1.5rem;
  font-weight: 700;
  color: white;
  flex-shrink: 0;
}

.login-brand h1 {
  font-size: 1.25rem;
}

.login-brand p {
  color: var(--text-muted);
  font-size: 0.85rem;
}

.login-btn {
  width: 100%;
  margin-top: 8px;
}

.back {
  display: block;
  text-align: center;
  margin-top: 20px;
  font-size: 0.85rem;
  color: var(--text-muted);
}
</style>
