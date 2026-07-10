<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { RouterLink } from 'vue-router'
import { api } from '@/services/api'
import type { HospitalConfig } from '@/types'

const config = ref<HospitalConfig | null>(null)
const healthOk = ref(false)

onMounted(async () => {
  try {
    const [health, cfg] = await Promise.all([api.health(), api.config()])
    healthOk.value = health.status === 'ok'
    config.value = cfg
  } catch {
    healthOk.value = false
  }
})

const features = [
  {
    title: 'Voice Demo',
    desc: 'Try the AI receptionist — speak naturally to book appointments, ask about doctors, and get hospital info.',
    to: '/demo',
    cta: 'Launch demo',
    accent: 'var(--success)',
  },
  {
    title: 'Text Chat',
    desc: 'Prefer typing? Chat with the same AI agent via text — same tools, same hospital knowledge.',
    to: '/chat',
    cta: 'Open chat',
    accent: 'var(--primary)',
  },
  {
    title: 'Book Appointment',
    desc: 'Browse doctors, check availability, and book a slot directly from the web form.',
    to: '/appointments',
    cta: 'Book now',
    accent: 'var(--warning)',
  },
  {
    title: 'Find a Doctor',
    desc: 'Search by name, specialty, or symptoms. View schedules and department details.',
    to: '/doctors',
    cta: 'Browse doctors',
    accent: '#a78bfa',
  },
]
</script>

<template>
  <div class="page">
    <div class="container">
      <section class="hero">
        <div class="hero-badge" :class="{ ok: healthOk, down: !healthOk }">
          {{ healthOk ? 'Backend online' : 'Backend offline' }}
        </div>
        <h1 class="page-title">{{ config?.name ?? 'SDM Multispeciality Hospital' }}</h1>
        <p class="page-subtitle hero-sub">
          {{ config?.opening_greeting ?? 'Your AI-powered hospital receptionist — available 24/7.' }}
        </p>
        <div class="hero-actions">
          <RouterLink to="/demo" class="btn btn-success">Try voice demo</RouterLink>
          <RouterLink to="/chat" class="btn btn-primary">Text chat</RouterLink>
        </div>
      </section>

      <section class="features grid-3">
        <article v-for="f in features" :key="f.title" class="feature card">
          <div class="feature-accent" :style="{ background: f.accent }" />
          <h2>{{ f.title }}</h2>
          <p>{{ f.desc }}</p>
          <RouterLink :to="f.to" class="btn btn-ghost feature-cta">{{ f.cta }}</RouterLink>
        </article>
      </section>
    </div>
  </div>
</template>

<style scoped>
.hero {
  text-align: center;
  padding: 48px 0 56px;
  max-width: 720px;
  margin: 0 auto;
}

.hero-badge {
  display: inline-block;
  padding: 4px 12px;
  border-radius: 20px;
  font-size: 0.8rem;
  font-weight: 600;
  margin-bottom: 16px;
}

.hero-badge.ok {
  background: #0d3d2a;
  color: var(--success);
}

.hero-badge.down {
  background: #3d1515;
  color: #ff7a7a;
}

.hero-sub {
  font-size: 1.05rem;
  margin-bottom: 28px;
}

.hero-actions {
  display: flex;
  gap: 12px;
  justify-content: center;
  flex-wrap: wrap;
}

.feature {
  position: relative;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.feature-accent {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  height: 3px;
}

.feature h2 {
  font-size: 1.1rem;
}

.feature p {
  color: var(--text-muted);
  font-size: 0.9rem;
  flex: 1;
}

.feature-cta {
  align-self: flex-start;
  margin-top: 8px;
}
</style>
