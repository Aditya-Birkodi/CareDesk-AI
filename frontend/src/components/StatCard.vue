<script setup lang="ts">
defineProps<{
  label: string
  value: string | number
  tone?: 'default' | 'green' | 'blue' | 'yellow' | 'red'
  icon?: string
  subtitle?: string
}>()
</script>

<template>
  <div class="stat-card" :class="tone ?? 'default'">
    <div class="stat-top">
      <span v-if="icon" class="stat-icon">{{ icon }}</span>
      <div class="stat-label">{{ label }}</div>
    </div>
    <div class="stat-value">{{ value }}</div>
    <div v-if="subtitle" class="stat-subtitle">{{ subtitle }}</div>
  </div>
</template>

<style scoped>
.stat-card {
  position: relative;
  background: var(--bg-elevated);
  border: 1px solid var(--border);
  border-radius: var(--radius-lg);
  padding: 18px 20px;
  overflow: hidden;
  transition: transform 0.2s, border-color 0.2s, box-shadow 0.2s;
}

.stat-card::before {
  content: '';
  position: absolute;
  top: 0;
  left: 0;
  width: 3px;
  height: 100%;
  background: var(--border);
  border-radius: 3px 0 0 3px;
}

.stat-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.25);
}

.stat-card.green::before { background: var(--success); }
.stat-card.blue::before { background: var(--primary); }
.stat-card.yellow::before { background: var(--warning); }
.stat-card.red::before { background: var(--danger); }

.stat-card.green:hover { border-color: #0d3d2a; }
.stat-card.blue:hover { border-color: #1d3d5c; }
.stat-card.yellow:hover { border-color: #3d3500; }
.stat-card.red:hover { border-color: #3d1515; }

.stat-top {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 10px;
}

.stat-icon {
  font-size: 1.1rem;
  line-height: 1;
}

.stat-label {
  font-size: 0.72rem;
  color: var(--text-muted);
  text-transform: uppercase;
  letter-spacing: 0.06em;
  font-weight: 600;
}

.stat-value {
  font-size: 2rem;
  font-weight: 800;
  line-height: 1.1;
  letter-spacing: -0.02em;
}

.green .stat-value { color: var(--success); }
.blue .stat-value { color: var(--primary); }
.yellow .stat-value { color: var(--warning); }
.red .stat-value { color: var(--danger); }

.stat-subtitle {
  margin-top: 6px;
  font-size: 0.75rem;
  color: var(--text-muted);
}
</style>
