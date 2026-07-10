<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { api } from '@/services/api'
import type { Doctor } from '@/types'
import { WEEKDAYS } from '@/types'

const doctors = ref<Doctor[]>([])
const selectedId = ref('')
const selectedDays = ref<string[]>([])
const slotStart = ref('09:00')
const slotEnd = ref('18:00')
const loading = ref(false)
const saving = ref(false)
const error = ref<string | null>(null)
const success = ref<string | null>(null)

const selected = () => doctors.value.find((d) => d.id === selectedId.value)

function formatHours(start: string, end: string) {
  const fmt = (t: string) => {
    const [h, m] = t.split(':').map(Number)
    const d = new Date(2000, 0, 1, h, m)
    return d.toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' })
  }
  return `${fmt(start)} – ${fmt(end)}`
}

async function load() {
  loading.value = true
  try {
    doctors.value = (await api.adminDoctors()).doctors
    if (!selectedId.value && doctors.value.length) {
      selectDoctor(doctors.value[0].id)
    } else if (selectedId.value) {
      selectDoctor(selectedId.value)
    }
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'Failed to load'
  } finally {
    loading.value = false
  }
}

function selectDoctor(id: string) {
  selectedId.value = id
  const doc = doctors.value.find((d) => d.id === id)
  selectedDays.value = doc ? [...doc.available_days] : []
  slotStart.value = doc?.slot_start ?? '09:00'
  slotEnd.value = doc?.slot_end ?? '18:00'
}

function toggleDay(day: string) {
  const idx = selectedDays.value.indexOf(day)
  if (idx >= 0) selectedDays.value.splice(idx, 1)
  else selectedDays.value.push(day)
}

async function save() {
  if (!selectedId.value) return
  if (slotStart.value >= slotEnd.value) {
    error.value = 'End time must be after start time'
    return
  }
  saving.value = true
  error.value = null
  success.value = null
  try {
    await api.updateAvailability(
      selectedId.value,
      selectedDays.value,
      slotStart.value,
      slotEnd.value,
    )
    success.value = 'Availability updated'
    await load()
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'Update failed'
  } finally {
    saving.value = false
  }
}

onMounted(load)
</script>

<template>
  <div>
    <div class="page-header">
      <h1>Availability</h1>
      <p>Set working days and daily hours for each doctor</p>
    </div>

    <div v-if="error" class="error-banner">{{ error }}</div>
    <div v-if="success" class="success-banner">{{ success }}</div>

    <div class="grid-2">
      <section class="card">
        <h2>Select doctor</h2>
        <div class="doctor-list">
          <button
            v-for="doc in doctors"
            :key="doc.id"
            class="doctor-item"
            :class="{ active: selectedId === doc.id }"
            @click="selectDoctor(doc.id)"
          >
            <strong>{{ doc.name }}</strong>
            <span>{{ doc.specialty }}</span>
            <small>
              {{ doc.available_days.length }} day(s) ·
              {{ formatHours(doc.slot_start, doc.slot_end) }}
            </small>
          </button>
        </div>
      </section>

      <section v-if="selected()" class="card">
        <h2>{{ selected()?.name }}</h2>
        <p class="meta">{{ selected()?.specialty }} · {{ selected()?.department }}</p>

        <div class="form-group">
          <label>Daily hours</label>
          <div class="time-row">
            <div>
              <span class="time-label">From</span>
              <input v-model="slotStart" type="time" />
            </div>
            <div>
              <span class="time-label">To</span>
              <input v-model="slotEnd" type="time" />
            </div>
          </div>
        </div>

        <div class="form-group">
          <label>Available days</label>
          <div class="day-picker">
            <button
              v-for="day in WEEKDAYS"
              :key="day"
              type="button"
              class="day-btn"
              :class="{ active: selectedDays.includes(day) }"
              @click="toggleDay(day)"
            >
              {{ day }}
            </button>
          </div>
        </div>

        <p class="note">
          30-minute appointment slots are generated between the start and end times on selected days.
        </p>

        <button
          class="btn btn-primary"
          :disabled="saving || !selectedDays.length"
          @click="save"
        >
          {{ saving ? 'Saving…' : 'Save availability' }}
        </button>
      </section>
    </div>
  </div>
</template>

<style scoped>
.page-header { margin-bottom: 24px; }
.page-header h1 { font-size: 1.5rem; }
.page-header p { color: var(--text-muted); font-size: 0.9rem; }

.success-banner {
  background: #0d3d2a;
  color: var(--success);
  padding: 12px 16px;
  border-radius: var(--radius);
  margin-bottom: 16px;
}

h2 { font-size: 1rem; margin-bottom: 14px; }
.meta { color: var(--text-muted); font-size: 0.9rem; margin-bottom: 20px; }

.doctor-list { display: flex; flex-direction: column; gap: 8px; }
.doctor-item {
  text-align: left;
  padding: 12px 14px;
  border: 1px solid var(--border);
  border-radius: var(--radius);
  background: var(--bg);
  cursor: pointer;
  color: var(--text);
}
.doctor-item.active {
  border-color: var(--primary);
  background: #1d2d3d;
}
.doctor-item span {
  display: block;
  font-size: 0.85rem;
  color: var(--success);
}
.doctor-item small {
  font-size: 0.75rem;
  color: var(--text-muted);
}

.time-row {
  display: flex;
  gap: 16px;
}

.time-row > div {
  flex: 1;
}

.time-label {
  display: block;
  font-size: 0.75rem;
  color: var(--text-muted);
  margin-bottom: 4px;
}

.time-row input[type='time'] {
  width: 100%;
  padding: 10px 12px;
  background: var(--bg);
  border: 1px solid var(--border);
  border-radius: 8px;
  color: var(--text);
}

.day-picker { display: flex; flex-direction: column; gap: 6px; }
.day-btn {
  padding: 10px 14px;
  border: 1px solid var(--border);
  border-radius: 8px;
  background: var(--bg);
  color: var(--text-muted);
  cursor: pointer;
  text-align: left;
  text-transform: capitalize;
}
.day-btn.active {
  background: #1d2d3d;
  border-color: var(--primary);
  color: var(--primary);
}

.note {
  font-size: 0.8rem;
  color: var(--text-muted);
  margin: 16px 0;
}
</style>
