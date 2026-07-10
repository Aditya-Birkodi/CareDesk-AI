<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { api } from '@/services/api'
import type { Appointment, Doctor } from '@/types'

const route = useRoute()

const doctors = ref<Doctor[]>([])
const appointments = ref<Appointment[]>([])
const slots = ref<string[]>([])
const loading = ref(false)
const error = ref<string | null>(null)
const success = ref<string | null>(null)

const doctorId = ref('')
const date = ref('')
const slot = ref('')
const patientName = ref('')
const patientPhone = ref('')
const statusFilter = ref('')

const selectedDoctor = computed(() => doctors.value.find((d: Doctor) => d.id === doctorId.value))

onMounted(async () => {
  try {
    const [docRes, apptRes] = await Promise.all([api.doctors(), api.appointments()])
    doctors.value = docRes.doctors
    appointments.value = apptRes.appointments
    const preselect = route.query.doctor as string | undefined
    if (preselect) doctorId.value = preselect
    date.value = new Date().toISOString().slice(0, 10)
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'Failed to load data'
  }
})

watch([doctorId, date], async () => {
  slot.value = ''
  slots.value = []
  if (!doctorId.value || !date.value) return
  try {
    const res = await api.slots(doctorId.value, date.value)
    slots.value = res.slots
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'Failed to load slots'
  }
})

async function book() {
  if (!doctorId.value || !slot.value || !patientName.value || !patientPhone.value) return
  loading.value = true
  error.value = null
  success.value = null
  try {
    const res = await api.bookAppointment({
      doctor_id: doctorId.value,
      appointment_datetime: slot.value,
      patient_name: patientName.value,
      patient_phone: patientPhone.value,
    })
    success.value = res.message
    patientName.value = ''
    patientPhone.value = ''
    slot.value = ''
    const apptRes = await api.appointments()
    appointments.value = apptRes.appointments
    const slotRes = await api.slots(doctorId.value, date.value)
    slots.value = slotRes.slots
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'Booking failed'
  } finally {
    loading.value = false
  }
}

async function cancel(id: string) {
  if (!confirm(`Cancel appointment ${id}?`)) return
  try {
    await api.cancelAppointment(id)
    appointments.value = (await api.appointments(statusFilter.value || undefined)).appointments
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'Cancel failed'
  }
}

watch(statusFilter, async () => {
  appointments.value = (await api.appointments(statusFilter.value || undefined)).appointments
})
</script>

<template>
  <div class="page">
    <div class="container">
      <h1 class="page-title">Appointments</h1>
      <p class="page-subtitle">Book a slot or view existing appointments.</p>

      <div class="grid-2">
        <section class="card">
          <h2>Book appointment</h2>

          <div v-if="error" class="error-banner">{{ error }}</div>
          <div v-if="success" class="success-banner">{{ success }}</div>

          <div class="form-group">
            <label>Doctor</label>
            <select v-model="doctorId">
              <option value="">Select a doctor</option>
              <option v-for="d in doctors" :key="d.id" :value="d.id">
                {{ d.name }} — {{ d.specialty }}
              </option>
            </select>
          </div>

          <div v-if="selectedDoctor" class="doctor-hint">
            Available: {{ selectedDoctor.available_days.map((d: string) => d.slice(0, 3)).join(', ') }}
          </div>

          <div class="form-group">
            <label>Date</label>
            <input v-model="date" type="date" />
          </div>

          <div class="form-group">
            <label>Time slot</label>
            <select v-model="slot" :disabled="!slots.length">
              <option value="">{{ slots.length ? 'Select a slot' : 'No slots available' }}</option>
              <option v-for="s in slots" :key="s" :value="s">{{ s }}</option>
            </select>
          </div>

          <div class="form-group">
            <label>Patient name</label>
            <input v-model="patientName" type="text" placeholder="Full name" />
          </div>

          <div class="form-group">
            <label>Phone</label>
            <input v-model="patientPhone" type="tel" placeholder="+91 98765 43210" />
          </div>

          <button
            class="btn btn-primary"
            :disabled="loading || !slot || !patientName || !patientPhone"
            @click="book"
          >
            {{ loading ? 'Booking…' : 'Book appointment' }}
          </button>
        </section>

        <section class="card">
          <div class="list-header">
            <h2>Your appointments</h2>
            <select v-model="statusFilter">
              <option value="">All</option>
              <option value="scheduled">Scheduled</option>
              <option value="cancelled">Cancelled</option>
            </select>
          </div>

          <div v-if="!appointments.length" class="empty-state">No appointments yet.</div>

          <div v-else class="appt-list">
            <article v-for="a in appointments" :key="a.id" class="appt-item">
              <div class="appt-top">
                <code>{{ a.id }}</code>
                <span class="badge" :class="`badge-${a.status}`">{{ a.status }}</span>
              </div>
              <p class="appt-patient">{{ a.patient_name }} · {{ a.patient_phone }}</p>
              <p class="appt-doctor">{{ a.doctor_name }}</p>
              <p class="appt-when">{{ a.appointment_display }}</p>
              <button
                v-if="a.status === 'scheduled'"
                class="btn btn-ghost btn-sm"
                @click="cancel(a.id)"
              >
                Cancel
              </button>
            </article>
          </div>
        </section>
      </div>
    </div>
  </div>
</template>

<style scoped>
h2 {
  font-size: 1.1rem;
  margin-bottom: 20px;
}

.doctor-hint {
  font-size: 0.85rem;
  color: var(--text-muted);
  margin: -8px 0 16px;
  text-transform: capitalize;
}

.success-banner {
  background: #0d3d2a;
  color: var(--success);
  padding: 12px 16px;
  border-radius: var(--radius);
  margin-bottom: 16px;
  font-size: 0.9rem;
}

.list-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.list-header h2 {
  margin-bottom: 0;
}

.list-header select {
  padding: 6px 10px;
  background: var(--bg);
  border: 1px solid var(--border);
  border-radius: 6px;
  color: var(--text);
}

.appt-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
  max-height: 520px;
  overflow-y: auto;
}

.appt-item {
  padding: 14px;
  background: var(--bg);
  border-radius: var(--radius);
  border: 1px solid var(--border);
}

.appt-top {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}

.appt-top code {
  color: var(--primary);
  font-size: 0.85rem;
}

.appt-patient {
  font-weight: 600;
  margin-bottom: 4px;
}

.appt-doctor {
  color: var(--success);
  font-size: 0.9rem;
}

.appt-when {
  color: var(--text-muted);
  font-size: 0.85rem;
  margin: 4px 0 10px;
}

.btn-sm {
  padding: 6px 12px;
  font-size: 0.8rem;
}
</style>
