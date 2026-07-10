<script setup lang="ts">
import { RouterLink, RouterView, useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const route = useRoute()
const router = useRouter()

const nav = [
  { to: '/admin/overview', label: 'Overview', icon: '📊' },
  { to: '/admin/doctors', label: 'Doctors', icon: '👨‍⚕️' },
  { to: '/admin/departments', label: 'Departments', icon: '🏥' },
  { to: '/admin/availability', label: 'Availability', icon: '📅' },
  { to: '/admin/slots', label: 'Time Slots', icon: '🕐' },
  { to: '/admin/profile', label: 'Profile', icon: '👤' },
]

function logout() {
  auth.logout()
  router.push('/admin/login')
}
</script>

<template>
  <div class="admin-shell">
    <aside class="sidebar">
      <div class="sidebar-brand">
        <strong>Admin</strong>
        <small>SDM Hospital</small>
      </div>
      <nav>
        <RouterLink
          v-for="item in nav"
          :key="item.to"
          :to="item.to"
          class="nav-item"
          :class="{ active: route.path === item.to }"
        >
          <span>{{ item.icon }}</span>
          {{ item.label }}
        </RouterLink>
      </nav>
      <div class="sidebar-footer">
        <p class="admin-name">{{ auth.admin?.name ?? 'Admin' }}</p>
        <p class="admin-email">{{ auth.admin?.email }}</p>
        <button class="btn btn-ghost btn-sm" @click="logout">Sign out</button>
        <RouterLink to="/" class="site-link">← Public site</RouterLink>
      </div>
    </aside>
    <div class="admin-content">
      <RouterView />
    </div>
  </div>
</template>

<style scoped>
.admin-shell {
  display: flex;
  min-height: 100vh;
}

.sidebar {
  width: 240px;
  flex-shrink: 0;
  background: var(--bg-elevated);
  border-right: 1px solid var(--border);
  display: flex;
  flex-direction: column;
  padding: 20px 0;
}

.sidebar-brand {
  padding: 0 20px 20px;
  border-bottom: 1px solid var(--border);
  margin-bottom: 12px;
}

.sidebar-brand small {
  color: var(--text-muted);
  font-size: 0.75rem;
}

.nav-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 20px;
  color: var(--text-muted);
  text-decoration: none;
  font-size: 0.9rem;
  font-weight: 500;
  transition: background 0.15s, color 0.15s;
}

.nav-item:hover {
  background: var(--border);
  color: var(--text);
  text-decoration: none;
}

.nav-item.active {
  background: #1d2d3d;
  color: var(--primary);
  border-right: 3px solid var(--primary);
}

.sidebar-footer {
  margin-top: auto;
  padding: 16px 20px;
  border-top: 1px solid var(--border);
}

.admin-name {
  font-weight: 600;
  font-size: 0.9rem;
}

.admin-email {
  color: var(--text-muted);
  font-size: 0.8rem;
  margin: 2px 0 12px;
}

.btn-sm {
  width: 100%;
  padding: 8px;
  font-size: 0.85rem;
  margin-bottom: 8px;
}

.site-link {
  display: block;
  text-align: center;
  font-size: 0.8rem;
  color: var(--text-muted);
}

.admin-content {
  flex: 1;
  overflow-y: auto;
  padding: 28px 32px;
  background: var(--bg);
}

@media (max-width: 768px) {
  .admin-shell {
    flex-direction: column;
  }
  .sidebar {
    width: 100%;
  }
  nav {
    display: flex;
    overflow-x: auto;
    padding: 0 12px;
  }
  .nav-item {
    white-space: nowrap;
    border-radius: 8px;
  }
  .nav-item.active {
    border-right: none;
  }
  .sidebar-footer {
    display: none;
  }
}
</style>
