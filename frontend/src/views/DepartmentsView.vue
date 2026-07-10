<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { api } from '@/services/api'
import type { Department } from '@/types'

const departments = ref<Department[]>([])
const loading = ref(true)
const error = ref<string | null>(null)

onMounted(async () => {
  try {
    const res = await api.departments()
    departments.value = res.departments
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'Failed to load departments'
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <div class="page">
    <div class="container">
      <h1 class="page-title">Departments</h1>
      <p class="page-subtitle">Locations, hours, and contact information for each hospital department.</p>

      <div v-if="error" class="error-banner">{{ error }}</div>
      <div v-if="loading" class="empty-state">Loading…</div>

      <div v-else class="grid-2">
        <article v-for="dept in departments" :key="dept.name" class="card dept-card">
          <h2>{{ dept.name }}</h2>
          <p class="desc">{{ dept.description }}</p>
          <dl class="info">
            <div>
              <dt>Location</dt>
              <dd>{{ dept.location }}</dd>
            </div>
            <div>
              <dt>Hours</dt>
              <dd>{{ dept.hours }}</dd>
            </div>
            <div>
              <dt>Phone</dt>
              <dd><a :href="`tel:${dept.phone}`">{{ dept.phone }}</a></dd>
            </div>
          </dl>
        </article>
      </div>
    </div>
  </div>
</template>

<style scoped>
.dept-card h2 {
  font-size: 1.15rem;
  margin-bottom: 8px;
  color: var(--primary);
}

.desc {
  color: var(--text-muted);
  font-size: 0.9rem;
  margin-bottom: 20px;
  line-height: 1.6;
}

.info {
  display: grid;
  gap: 12px;
}

.info dt {
  font-size: 0.75rem;
  color: var(--text-muted);
  text-transform: uppercase;
  margin-bottom: 2px;
}

.info dd {
  font-size: 0.95rem;
}
</style>
