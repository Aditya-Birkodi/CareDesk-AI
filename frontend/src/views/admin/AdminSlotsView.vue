<script setup lang="ts">
import { onMounted, ref, watch } from 'vue'
import { api } from '@/services/api'
import type { Doctor, SlotSchedule } from '@/types'

const doctors = ref<Doctor[]>([])
const doctorId = ref('')
const date = ref(new Date().toISOString().slice(0, 10))
const schedule = ref<SlotSchedule | null>(null)
const loading = ref(false)
const error = ref<string | null>(null)

async function loadDoctors() {
  try {
    doctors.value = (await api.adminDoctors()).doctors
    if (!doctorId.value && doctors.value.length) {
      doctorId.value = doctors.value[0].id
    }
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'Failed to load doctors'
  }
}

async function loadSlots() {
  if (!doctorId.value || !date.value) return
  loading.value = true
  error.value = null
  try {
    schedule.value = await api.adminSlots(doctorId.value, date.value)
  } catch (e) {
    schedule.value = null
    error.value = e instanceof Error ? e.message : 'Failed to load slots'
  } finally {
    loading.value = false
  }
}

watch([doctorId, date], loadSlots)

onMounted(async () => {
  await loadDoctors()
  await loadSlots()
})
</script>

<template>
  <div>
    <div class="page-header">
      <div>
        <h1>Time Slots</h1>
        <p>View booked and open appointment slots per doctor</p>
      </div>
    </div>

    <div class="filters card">
      <div class="form-group">
        <label>Doctor</label>
        <select v-model="doctorId">
          <option v-for="doc in doctors" :key="doc.id" :value="doc.id">
            {{ doc.name }} — {{ doc.specialty }}
          </option>
        </select>
      </div>
      <div class="form-group">
        <label>Date</label>
        <input v-model="date" type="date" />
      </div>
      <button class="btn btn-ghost" @click="loadSlots" :disabled="loading">Refresh</button>
    </div>

    <div v-if="error" class="error-banner">{{ error }}</div>

    <div v-if="schedule && schedule.doctor_available" class="summary">
      <div class="summary-card card hours">
        <span class="label">Hours</span>
        <strong>{{ schedule.slot_start_display }} – {{ schedule.slot_end_display }}</strong>
      </div>
      <div class="summary-card card">
        <span class="label">Total slots</span>
        <strong>{{ schedule.total_slots }}</strong>
      </div>
      <div class="summary-card card available">
        <span class="label">Available</span>
        <strong>{{ schedule.available_count }}</strong>
      </div>
      <div class="summary-card card booked">
        <span class="label">Booked</span>
        <strong>{{ schedule.booked_count }}</strong>
      </div>
    </div>

    <div v-if="loading" class="empty-state">Loading slots…</div>

    <div v-else-if="schedule && !schedule.doctor_available" class="card notice">
      <strong>{{ schedule.doctor_name }}</strong> does not see patients on
      {{ schedule.weekday }}s.
    </div>

    <div v-else-if="schedule" class="slots-grid">
      <article
        v-for="slot in schedule.slots"
        :key="slot.datetime"
        class="slot-card"
        :class="slot.available ? 'open' : 'taken'"
      >
        <div class="slot-time">{{ slot.time_display }}</div>
        <div class="slot-status">
          {{ slot.available ? 'Available' : 'Booked' }}
        </div>
        <template v-if="!slot.available">
          <p class="patient">{{ slot.patient_name }}</p>
          <p class="phone">{{ slot.patient_phone }}</p>
          <code class="appt-id">{{ slot.appointment_id }}</code>
        </template>
      </article>
    </div>
  </div>
</template>

<style scoped>
.page-header {
  margin-bottom: 24px;
}

.page-header h1 {
  font-size: 1.5rem;
}

.page-header p {
  color: var(--text-muted);
  font-size: 0.9rem;
}

.filters {
  display: flex;
  gap: 16px;
  align-items: flex-end;
  flex-wrap: wrap;
  margin-bottom: 20px;
}

.filters .form-group {
  margin: 0;
  min-width: 200px;
}

.summary {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(120px, 1fr));
  gap: 12px;
  margin-bottom: 20px;
}

.summary-card {
  text-align: center;
  padding: 16px;
}

.summary-card .label {
  display: block;
  font-size: 0.75rem;
  color: var(--text-muted);
  text-transform: uppercase;
  margin-bottom: 4px;
}

.summary-card strong {
  font-size: 1.5rem;
}

.summary-card.hours strong {
  font-size: 1rem;
}

.summary-card.available strong {
  color: var(--success);
}

.summary-card.booked strong {
  color: var(--danger);
}

.notice {
  padding: 20px;
  color: var(--text-muted);
}

.slots-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(160px, 1fr));
  gap: 12px;
}

.slot-card {
  border-radius: var(--radius);
  padding: 14px;
  border: 1px solid var(--border);
  background: var(--bg-elevated);
}

.slot-card.open {
  border-color: #0d3d2a;
  background: #0d3d2a22;
}

.slot-card.taken {
  border-color: #3d1515;
  background: #3d151522;
}

.slot-time {
  font-size: 1.1rem;
  font-weight: 700;
  margin-bottom: 4px;
}

.slot-status {
  font-size: 0.75rem;
  font-weight: 600;
  text-transform: uppercase;
  margin-bottom: 8px;
}

.slot-card.open .slot-status {
  color: var(--success);
}

.slot-card.taken .slot-status {
  color: #ff7a7a;
}

.patient {
  font-weight: 600;
  font-size: 0.9rem;
}

.phone {
  font-size: 0.8rem;
  color: var(--text-muted);
  margin: 2px 0 6px;
}

.appt-id {
  font-size: 0.7rem;
  color: var(--primary);
}
</style>
