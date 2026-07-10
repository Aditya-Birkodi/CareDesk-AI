<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { api } from '@/services/api'
import type { Department, Doctor } from '@/types'
import { WEEKDAYS } from '@/types'

const doctors = ref<Doctor[]>([])
const departments = ref<Department[]>([])
const loading = ref(false)
const error = ref<string | null>(null)
const success = ref<string | null>(null)
const showForm = ref(false)
const editingId = ref<string | null>(null)

const form = ref({
  name: '',
  specialty: '',
  department: '',
  bio: '',
  id: '',
  symptoms: '',
  available_days: [] as string[],
  slot_start: '09:00',
  slot_end: '18:00',
})

const isEditing = () => editingId.value !== null

async function load() {
  loading.value = true
  error.value = null
  try {
    const [d, dept] = await Promise.all([api.adminDoctors(), api.adminDepartments()])
    doctors.value = d.doctors
    departments.value = dept.departments
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'Failed to load'
  } finally {
    loading.value = false
  }
}

function openAddForm() {
  editingId.value = null
  form.value = {
    name: '',
    specialty: '',
    department: '',
    bio: '',
    id: '',
    symptoms: '',
    available_days: [],
    slot_start: '09:00',
    slot_end: '18:00',
  }
  showForm.value = true
}

function openEditForm(doc: Doctor) {
  editingId.value = doc.id
  form.value = {
    name: doc.name,
    specialty: doc.specialty,
    department: doc.department,
    bio: doc.bio,
    id: doc.id,
    symptoms: doc.symptoms?.join(', ') ?? '',
    available_days: [...doc.available_days],
    slot_start: doc.slot_start ?? '09:00',
    slot_end: doc.slot_end ?? '18:00',
  }
  showForm.value = true
  success.value = null
  error.value = null
}

function cancelForm() {
  showForm.value = false
  editingId.value = null
}

function toggleDay(day: string) {
  const idx = form.value.available_days.indexOf(day)
  if (idx >= 0) form.value.available_days.splice(idx, 1)
  else form.value.available_days.push(day)
}

async function submit() {
  error.value = null
  success.value = null
  if (form.value.slot_start >= form.value.slot_end) {
    error.value = 'End time must be after start time'
    return
  }
  const symptoms = form.value.symptoms
    ? form.value.symptoms.split(',').map((s) => s.trim()).filter(Boolean)
    : []

  try {
    if (isEditing()) {
      await api.updateDoctor(editingId.value!, {
        name: form.value.name,
        specialty: form.value.specialty,
        department: form.value.department,
        bio: form.value.bio,
        symptoms,
        available_days: form.value.available_days,
        slot_start: form.value.slot_start,
        slot_end: form.value.slot_end,
      })
      success.value = 'Doctor updated successfully'
    } else {
      await api.createDoctor({
        name: form.value.name,
        specialty: form.value.specialty,
        department: form.value.department,
        bio: form.value.bio,
        id: form.value.id || undefined,
        symptoms: symptoms.length ? symptoms : undefined,
        available_days: form.value.available_days,
        slot_start: form.value.slot_start,
        slot_end: form.value.slot_end,
      })
      success.value = 'Doctor added successfully'
    }
    showForm.value = false
    editingId.value = null
    await load()
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'Save failed'
  }
}

async function remove(id: string) {
  if (!confirm(`Delete doctor ${id}?`)) return
  try {
    await api.deleteDoctor(id)
    if (editingId.value === id) cancelForm()
    await load()
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'Delete failed'
  }
}

onMounted(load)
</script>

<template>
  <div>
    <div class="page-header">
      <div>
        <h1>Doctors</h1>
        <p>Manage hospital doctor directory</p>
      </div>
      <button class="btn btn-primary" @click="openAddForm">+ Add doctor</button>
    </div>

    <div v-if="error" class="error-banner">{{ error }}</div>
    <div v-if="success" class="success-banner">{{ success }}</div>

    <div v-if="showForm" class="card form-card">
      <h2>{{ isEditing() ? 'Edit doctor' : 'Add doctor' }}</h2>
      <div class="grid-2">
        <div class="form-group">
          <label>Full name *</label>
          <input v-model="form.name" placeholder="Dr. Jane Doe" />
        </div>
        <div class="form-group">
          <label>ID {{ isEditing() ? '' : '(optional)' }}</label>
          <input
            v-model="form.id"
            placeholder="dr-doe"
            :disabled="isEditing()"
          />
        </div>
        <div class="form-group">
          <label>Specialty *</label>
          <input v-model="form.specialty" />
        </div>
        <div class="form-group">
          <label>Department *</label>
          <select v-model="form.department">
            <option value="">Select department</option>
            <option v-for="d in departments" :key="d.name" :value="d.name">{{ d.name }}</option>
          </select>
        </div>
      </div>
      <div class="form-group">
        <label>Bio</label>
        <textarea v-model="form.bio" rows="3" />
      </div>
      <div class="form-group">
        <label>Symptoms (comma-separated)</label>
        <input v-model="form.symptoms" placeholder="headache, fever, cough" />
      </div>
      <div class="form-group">
        <label>Available days</label>
        <div class="day-picker">
          <button
            v-for="day in WEEKDAYS"
            :key="day"
            type="button"
            class="day-btn"
            :class="{ active: form.available_days.includes(day) }"
            @click="toggleDay(day)"
          >
            {{ day.slice(0, 3) }}
          </button>
        </div>
      </div>
      <div class="form-group">
        <label>Daily hours</label>
        <div class="time-row">
          <div>
            <span class="time-label">From</span>
            <input v-model="form.slot_start" type="time" />
          </div>
          <div>
            <span class="time-label">To</span>
            <input v-model="form.slot_end" type="time" />
          </div>
        </div>
      </div>
      <div class="form-actions">
        <button class="btn btn-primary" @click="submit">
          {{ isEditing() ? 'Update doctor' : 'Save doctor' }}
        </button>
        <button class="btn btn-ghost" @click="cancelForm">Cancel</button>
      </div>
    </div>

    <div class="card panel">
      <table v-if="doctors.length">
        <thead>
          <tr>
            <th>ID</th>
            <th>Name</th>
            <th>Specialty</th>
            <th>Department</th>
            <th>Days</th>
            <th>Hours</th>
            <th></th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="doc in doctors" :key="doc.id" :class="{ selected: editingId === doc.id }">
            <td><code>{{ doc.id }}</code></td>
            <td>{{ doc.name }}</td>
            <td>{{ doc.specialty }}</td>
            <td>{{ doc.department }}</td>
            <td>{{ doc.available_days.map((d) => d.slice(0, 3)).join(', ') }}</td>
            <td>{{ doc.slot_start }} – {{ doc.slot_end }}</td>
            <td class="actions">
              <button class="btn btn-ghost btn-sm" @click="openEditForm(doc)">Edit</button>
              <button class="btn btn-ghost btn-sm danger" @click="remove(doc.id)">Delete</button>
            </td>
          </tr>
        </tbody>
      </table>
      <div v-else-if="!loading" class="empty-state">No doctors yet</div>
    </div>
  </div>
</template>

<style scoped>
.page-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 24px;
}
.page-header h1 { font-size: 1.5rem; }
.page-header p { color: var(--text-muted); font-size: 0.9rem; }

.form-card { margin-bottom: 24px; }
.form-card h2 { font-size: 1.1rem; margin-bottom: 16px; }

.success-banner {
  background: #0d3d2a;
  color: var(--success);
  padding: 12px 16px;
  border-radius: var(--radius);
  margin-bottom: 16px;
}

.day-picker { display: flex; gap: 6px; flex-wrap: wrap; }
.day-btn {
  padding: 8px 12px;
  border: 1px solid var(--border);
  border-radius: 8px;
  background: var(--bg);
  color: var(--text-muted);
  cursor: pointer;
  text-transform: capitalize;
}
.day-btn.active {
  background: #1d2d3d;
  border-color: var(--primary);
  color: var(--primary);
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

.form-actions { display: flex; gap: 10px; margin-top: 8px; }
.panel { overflow-x: auto; }
.actions { display: flex; gap: 6px; white-space: nowrap; }
.btn-sm { padding: 4px 10px; font-size: 0.8rem; }
.btn-sm.danger { color: #ff7a7a; }
tr.selected td { background: #1d2d3d; }
input:disabled { opacity: 0.6; cursor: not-allowed; }
</style>
