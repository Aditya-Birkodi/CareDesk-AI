<script setup lang="ts">
import { onMounted, ref, watch } from 'vue'
import { RouterLink } from 'vue-router'
import { api } from '@/services/api'
import type { Doctor } from '@/types'

const doctors = ref<Doctor[]>([])
const query = ref('')
const loading = ref(true)
const error = ref<string | null>(null)
const selected = ref<Doctor | null>(null)

async function load() {
  loading.value = true
  error.value = null
  try {
    const res = await api.doctors(query.value || undefined)
    doctors.value = res.doctors
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'Failed to load doctors'
  } finally {
    loading.value = false
  }
}

let debounceTimer: ReturnType<typeof setTimeout>
watch(query, () => {
  clearTimeout(debounceTimer)
  debounceTimer = setTimeout(load, 300)
})

onMounted(load)
</script>

<template>
  <div class="page">
    <div class="container">
      <h1 class="page-title">Doctors</h1>
      <p class="page-subtitle">Search by name, specialty, department, or symptoms.</p>

      <div class="search-bar">
        <input
          v-model="query"
          type="search"
          placeholder="e.g. cardiologist, headache, Dr. Sharma"
        />
      </div>

      <div v-if="error" class="error-banner">{{ error }}</div>
      <div v-if="loading" class="empty-state">Loading…</div>

      <div v-else class="layout">
        <div class="grid-3">
          <article
            v-for="doc in doctors"
            :key="doc.id"
            class="card doctor-card"
            :class="{ selected: selected?.id === doc.id }"
            @click="selected = doc"
          >
            <div class="doctor-id">{{ doc.id }}</div>
            <h2>{{ doc.name }}</h2>
            <p class="specialty">{{ doc.specialty }}</p>
            <p class="dept">{{ doc.department }}</p>
            <div class="days">
              <span v-for="d in doc.available_days" :key="d" class="day">{{ d.slice(0, 3) }}</span>
            </div>
          </article>
        </div>

        <aside v-if="selected" class="detail card">
          <button class="close" @click="selected = null">×</button>
          <h2>{{ selected.name }}</h2>
          <p class="meta">{{ selected.specialty }} · {{ selected.department }}</p>
          <p class="bio">{{ selected.bio }}</p>
          <div v-if="selected.symptoms?.length" class="symptoms">
            <strong>Common symptoms</strong>
            <div class="tags">
              <span v-for="s in selected.symptoms" :key="s" class="tag">{{ s }}</span>
            </div>
          </div>
          <div class="schedule">
            <strong>Available days</strong>
            <p>{{ selected.available_days.map((d: string) => d.charAt(0).toUpperCase() + d.slice(1)).join(', ') }}</p>
          </div>
          <RouterLink :to="`/appointments?doctor=${selected.id}`" class="btn btn-primary">
            Book appointment
          </RouterLink>
        </aside>
      </div>

      <div v-if="!loading && !doctors.length" class="empty-state">No doctors match your search.</div>
    </div>
  </div>
</template>

<style scoped>
.search-bar {
  margin-bottom: 24px;
}

.search-bar input {
  width: 100%;
  max-width: 480px;
  padding: 12px 16px;
  background: var(--bg-elevated);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  color: var(--text);
  font-size: 1rem;
}

.layout {
  display: grid;
  gap: 24px;
}

@media (min-width: 1000px) {
  .layout {
    grid-template-columns: 1fr 340px;
  }
}

.doctor-card {
  cursor: pointer;
  transition: border-color 0.15s;
}

.doctor-card:hover,
.doctor-card.selected {
  border-color: var(--primary);
}

.doctor-id {
  font-size: 0.75rem;
  color: var(--primary);
  font-weight: 600;
  margin-bottom: 4px;
}

.doctor-card h2 {
  font-size: 1.05rem;
  margin-bottom: 4px;
}

.specialty {
  color: var(--success);
  font-size: 0.9rem;
  font-weight: 500;
}

.dept {
  color: var(--text-muted);
  font-size: 0.85rem;
  margin: 4px 0 12px;
}

.days {
  display: flex;
  gap: 4px;
  flex-wrap: wrap;
}

.day {
  font-size: 0.7rem;
  padding: 2px 6px;
  background: var(--bg);
  border-radius: 4px;
  color: var(--text-muted);
  text-transform: capitalize;
}

.detail {
  position: sticky;
  top: 80px;
}

.detail .close {
  float: right;
  background: none;
  border: none;
  color: var(--text-muted);
  font-size: 1.5rem;
  cursor: pointer;
  line-height: 1;
}

.detail .meta {
  color: var(--text-muted);
  margin-bottom: 16px;
}

.detail .bio {
  font-size: 0.9rem;
  line-height: 1.6;
  margin-bottom: 16px;
}

.symptoms,
.schedule {
  margin-bottom: 16px;
}

.symptoms strong,
.schedule strong {
  display: block;
  font-size: 0.8rem;
  color: var(--text-muted);
  text-transform: uppercase;
  margin-bottom: 8px;
}

.tags {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.tag {
  padding: 4px 10px;
  background: var(--bg);
  border-radius: 20px;
  font-size: 0.8rem;
}
</style>
