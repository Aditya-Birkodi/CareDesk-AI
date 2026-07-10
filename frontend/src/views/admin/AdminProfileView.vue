<script setup lang="ts">
import { ref } from 'vue'
import { useAuthStore } from '@/stores/auth'
import { api } from '@/services/api'

const auth = useAuthStore()

const name = ref(auth.admin?.name ?? '')
const email = ref(auth.admin?.email ?? '')
const currentPassword = ref('')
const newPassword = ref('')
const confirmPassword = ref('')

const profileMsg = ref<string | null>(null)
const profileErr = ref<string | null>(null)
const passwordMsg = ref<string | null>(null)
const passwordErr = ref<string | null>(null)
const saving = ref(false)

async function saveProfile() {
  profileMsg.value = null
  profileErr.value = null
  saving.value = true
  try {
    const res = await api.updateProfile({
      name: name.value || undefined,
      email: email.value || undefined,
    })
    auth.admin = res.admin
    profileMsg.value = 'Profile updated'
  } catch (e) {
    profileErr.value = e instanceof Error ? e.message : 'Update failed'
  } finally {
    saving.value = false
  }
}

async function savePassword() {
  passwordMsg.value = null
  passwordErr.value = null
  if (newPassword.value !== confirmPassword.value) {
    passwordErr.value = 'Passwords do not match'
    return
  }
  saving.value = true
  try {
    await api.changePassword(currentPassword.value, newPassword.value)
    passwordMsg.value = 'Password changed successfully'
    currentPassword.value = ''
    newPassword.value = ''
    confirmPassword.value = ''
  } catch (e) {
    passwordErr.value = e instanceof Error ? e.message : 'Password change failed'
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <div>
    <div class="page-header">
      <h1>Admin Profile</h1>
      <p>Your account details and security settings</p>
    </div>

    <div class="grid-2">
      <section class="card">
        <h2>Account details</h2>
        <div v-if="profileErr" class="error-banner">{{ profileErr }}</div>
        <div v-if="profileMsg" class="success-banner">{{ profileMsg }}</div>

        <div class="form-group">
          <label>Display name</label>
          <input v-model="name" />
        </div>
        <div class="form-group">
          <label>Email</label>
          <input v-model="email" type="email" />
        </div>
        <div class="meta-row">
          <span>Member since</span>
          <span>{{ auth.admin?.created_at ? new Date(auth.admin.created_at).toLocaleDateString() : '—' }}</span>
        </div>
        <button class="btn btn-primary" :disabled="saving" @click="saveProfile">
          Save profile
        </button>
      </section>

      <section class="card">
        <h2>Change password</h2>
        <div v-if="passwordErr" class="error-banner">{{ passwordErr }}</div>
        <div v-if="passwordMsg" class="success-banner">{{ passwordMsg }}</div>

        <div class="form-group">
          <label>Current password</label>
          <input v-model="currentPassword" type="password" autocomplete="current-password" />
        </div>
        <div class="form-group">
          <label>New password</label>
          <input v-model="newPassword" type="password" autocomplete="new-password" />
        </div>
        <div class="form-group">
          <label>Confirm new password</label>
          <input v-model="confirmPassword" type="password" autocomplete="new-password" />
        </div>
        <button class="btn btn-primary" :disabled="saving" @click="savePassword">
          Update password
        </button>
      </section>
    </div>
  </div>
</template>

<style scoped>
.page-header { margin-bottom: 24px; }
.page-header h1 { font-size: 1.5rem; }
.page-header p { color: var(--text-muted); font-size: 0.9rem; }

h2 { font-size: 1rem; margin-bottom: 16px; }

.success-banner {
  background: #0d3d2a;
  color: var(--success);
  padding: 12px 16px;
  border-radius: var(--radius);
  margin-bottom: 16px;
  font-size: 0.9rem;
}

.meta-row {
  display: flex;
  justify-content: space-between;
  padding: 12px 0;
  margin-bottom: 16px;
  border-top: 1px solid var(--border);
  font-size: 0.9rem;
  color: var(--text-muted);
}
</style>
