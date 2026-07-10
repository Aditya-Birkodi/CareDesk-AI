<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { api } from '@/services/api'
import type { Department } from '@/types'

const departments = ref<Department[]>([])
const loading = ref(false)
const error = ref<string | null>(null)
const success = ref<string | null>(null)
const showForm = ref(false)
const editingName = ref<string | null>(null)

const form = ref({
  name: '',
  description: '',
  location: '',
  hours: '',
  phone: '',
})

const isEditing = () => editingName.value !== null

async function load() {
  loading.value = true
  error.value = null
  try {
    departments.value = (await api.adminDepartments()).departments
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'Failed to load'
  } finally {
    loading.value = false
  }
}

function openAddForm() {
  editingName.value = null
  form.value = { name: '', description: '', location: '', hours: '', phone: '' }
  showForm.value = true
}

function openEditForm(dept: Department) {
  editingName.value = dept.name
  form.value = {
    name: dept.name,
    description: dept.description,
    location: dept.location,
    hours: dept.hours,
    phone: dept.phone,
  }
  showForm.value = true
  success.value = null
  error.value = null
}

function cancelForm() {
  showForm.value = false
  editingName.value = null
}

async function submit() {
  error.value = null
  success.value = null
  try {
    if (isEditing()) {
      await api.updateDepartment(editingName.value!, {
        name: form.value.name,
        description: form.value.description,
        location: form.value.location,
        hours: form.value.hours,
        phone: form.value.phone,
      })
      success.value = 'Department updated'
    } else {
      await api.createDepartment(form.value)
      success.value = 'Department added'
    }
    showForm.value = false
    editingName.value = null
    await load()
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'Save failed'
  }
}

async function remove(name: string) {
  if (!confirm(`Delete department "${name}"?`)) return
  try {
    await api.deleteDepartment(name)
    if (editingName.value === name) cancelForm()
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
        <h1>Departments</h1>
        <p>Manage hospital departments</p>
      </div>
      <button class="btn btn-primary" @click="openAddForm">+ Add department</button>
    </div>

    <div v-if="error" class="error-banner">{{ error }}</div>
    <div v-if="success" class="success-banner">{{ success }}</div>

    <div v-if="showForm" class="card form-card">
      <h2>{{ isEditing() ? 'Edit department' : 'Add department' }}</h2>
      <div class="form-group">
        <label>Name *</label>
        <input v-model="form.name" />
      </div>
      <div class="form-group">
        <label>Description</label>
        <textarea v-model="form.description" rows="2" />
      </div>
      <div class="grid-2">
        <div class="form-group">
          <label>Location</label>
          <input v-model="form.location" />
        </div>
        <div class="form-group">
          <label>Phone</label>
          <input v-model="form.phone" />
        </div>
      </div>
      <div class="form-group">
        <label>Hours</label>
        <input v-model="form.hours" placeholder="Mon–Fri 9:00 AM–6:00 PM" />
      </div>
      <div class="form-actions">
        <button class="btn btn-primary" @click="submit">
          {{ isEditing() ? 'Update department' : 'Save' }}
        </button>
        <button class="btn btn-ghost" @click="cancelForm">Cancel</button>
      </div>
    </div>

    <div class="grid-2">
      <article
        v-for="dept in departments"
        :key="dept.name"
        class="card dept-card"
        :class="{ selected: editingName === dept.name }"
      >
        <div class="dept-head">
          <h2>{{ dept.name }}</h2>
          <div class="actions">
            <button class="btn btn-ghost btn-sm" @click="openEditForm(dept)">Edit</button>
            <button class="btn btn-ghost btn-sm danger" @click="remove(dept.name)">Delete</button>
          </div>
        </div>
        <p class="desc">{{ dept.description }}</p>
        <dl>
          <div><dt>Location</dt><dd>{{ dept.location || '—' }}</dd></div>
          <div><dt>Hours</dt><dd>{{ dept.hours || '—' }}</dd></div>
          <div><dt>Phone</dt><dd>{{ dept.phone || '—' }}</dd></div>
        </dl>
      </article>
    </div>

    <div v-if="!departments.length && !loading" class="empty-state">No departments</div>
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
.form-actions { display: flex; gap: 10px; }

.dept-card h2 { font-size: 1.05rem; color: var(--primary); }
.dept-card.selected { border-color: var(--primary); }
.dept-head { display: flex; justify-content: space-between; align-items: center; gap: 12px; margin-bottom: 8px; }
.actions { display: flex; gap: 6px; flex-shrink: 0; }
.desc { color: var(--text-muted); font-size: 0.9rem; margin-bottom: 12px; }
dl { display: grid; gap: 8px; font-size: 0.85rem; }
dt { color: var(--text-muted); font-size: 0.75rem; text-transform: uppercase; }
.btn-sm { padding: 4px 10px; font-size: 0.8rem; }
.btn-sm.danger { color: #ff7a7a; }
</style>
