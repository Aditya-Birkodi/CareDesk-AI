import type {
  AdminStats,
  AdminUser,
  Appointment,
  CallSession,
  CallTurn,
  Department,
  Doctor,
  FaqEntry,
  HospitalConfig,
  LiveKitTokenResponse,
  SlotSchedule,
} from '@/types'
import { getAdminToken } from '@/stores/auth'

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? ''

function authHeaders(): HeadersInit {
  const headers: HeadersInit = { 'Content-Type': 'application/json' }
  const token = getAdminToken()
  if (token) {
    headers['Authorization'] = `Bearer ${token}`
  }
  return headers
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, init)
  if (!res.ok) {
    const body = await res.json().catch(() => ({}))
    const detail = body.detail
    const message = typeof detail === 'string' ? detail : `Request failed: ${res.status}`
    throw new Error(message)
  }
  return res.json() as Promise<T>
}

export const api = {
  health: () => request<{ status: string; version: string }>('/api/v1/health'),

  config: () => request<HospitalConfig>('/api/v1/config'),

  login: (email: string, password: string) =>
    request<{ access_token: string; token_type: string; admin: AdminUser }>(
      '/api/v1/auth/login',
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email, password }),
      },
    ),

  getMe: () => request<{ admin: AdminUser }>('/api/v1/auth/me', { headers: authHeaders() }),

  updateProfile: (body: { name?: string; email?: string }) =>
    request<{ admin: AdminUser }>('/api/v1/auth/me', {
      method: 'PUT',
      headers: authHeaders(),
      body: JSON.stringify(body),
    }),

  changePassword: (current_password: string, new_password: string) =>
    request<{ message: string }>('/api/v1/auth/change-password', {
      method: 'POST',
      headers: authHeaders(),
      body: JSON.stringify({ current_password, new_password }),
    }),

  doctors: (q?: string) =>
    request<{ doctors: Doctor[] }>(
      q ? `/api/v1/catalog/doctors?q=${encodeURIComponent(q)}` : '/api/v1/catalog/doctors',
    ),

  doctor: (id: string) => request<{ doctor: Doctor }>(`/api/v1/catalog/doctors/${id}`),

  departments: () => request<{ departments: Department[] }>('/api/v1/catalog/departments'),

  faq: (q?: string) =>
    request<{ faq: FaqEntry[] }>(
      q ? `/api/v1/catalog/faq?q=${encodeURIComponent(q)}` : '/api/v1/catalog/faq',
    ),

  appointments: (status?: string) => {
    const params = status ? `?status=${status}` : ''
    return request<{ appointments: Appointment[] }>(`/api/v1/appointments${params}`)
  },

  slots: (doctorId: string, date: string) =>
    request<{ doctor_id: string; doctor_name: string; date: string; slots: string[] }>(
      `/api/v1/appointments/slots?doctor_id=${encodeURIComponent(doctorId)}&date=${date}`,
    ),

  bookAppointment: (body: {
    doctor_id: string
    appointment_datetime: string
    patient_name: string
    patient_phone: string
  }) =>
    request<Record<string, string>>('/api/v1/appointments', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    }),

  cancelAppointment: (id: string) =>
    request<Record<string, string>>(`/api/v1/appointments/${id}/cancel`, { method: 'POST' }),

  chat: (message: string, sessionId?: string) =>
    request<{ session_id: string; reply: string }>('/api/v1/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message, session_id: sessionId }),
    }),

  fetchLiveKitToken: () =>
    request<LiveKitTokenResponse>('/api/v1/livekit/token', { method: 'POST' }),

  adminStats: () =>
    request<AdminStats>('/api/v1/admin/stats', { headers: authHeaders() }),

  adminAppointments: (status?: string) => {
    const params = status ? `?status=${status}` : ''
    return request<{ appointments: Appointment[] }>(
      `/api/v1/admin/appointments${params}`,
      { headers: authHeaders() },
    )
  },

  adminCalls: (sessionId?: string) => {
    const params = new URLSearchParams({ limit: '100' })
    if (sessionId) params.set('session_id', sessionId)
    return request<{ sessions: CallSession[]; turns: CallTurn[] }>(
      `/api/v1/admin/calls?${params}`,
      { headers: authHeaders() },
    )
  },

  adminSlots: (doctorId: string, date: string) =>
    request<SlotSchedule>(
      `/api/v1/admin/slots?doctor_id=${encodeURIComponent(doctorId)}&date=${date}`,
      { headers: authHeaders() },
    ),

  adminDoctors: () =>
    request<{ doctors: Doctor[] }>('/api/v1/admin/doctors', { headers: authHeaders() }),

  createDoctor: (body: {
    name: string
    specialty: string
    department: string
    bio?: string
    id?: string
    symptoms?: string[]
    available_days: string[]
    slot_start?: string
    slot_end?: string
  }) =>
    request<{ doctor: Doctor }>('/api/v1/admin/doctors', {
      method: 'POST',
      headers: authHeaders(),
      body: JSON.stringify(body),
    }),

  updateDoctor: (id: string, body: Partial<Doctor>) =>
    request<{ doctor: Doctor }>(`/api/v1/admin/doctors/${id}`, {
      method: 'PUT',
      headers: authHeaders(),
      body: JSON.stringify(body),
    }),

  updateAvailability: (
    id: string,
    available_days: string[],
    slot_start?: string,
    slot_end?: string,
  ) =>
    request<{ doctor: Doctor }>(`/api/v1/admin/doctors/${id}/availability`, {
      method: 'PATCH',
      headers: authHeaders(),
      body: JSON.stringify({ available_days, slot_start, slot_end }),
    }),

  deleteDoctor: (id: string) =>
    request<{ message: string }>(`/api/v1/admin/doctors/${id}`, {
      method: 'DELETE',
      headers: authHeaders(),
    }),

  adminDepartments: () =>
    request<{ departments: Department[] }>('/api/v1/admin/departments', {
      headers: authHeaders(),
    }),

  createDepartment: (body: Department) =>
    request<{ department: Department }>('/api/v1/admin/departments', {
      method: 'POST',
      headers: authHeaders(),
      body: JSON.stringify(body),
    }),

  updateDepartment: (name: string, body: Partial<Department>) =>
    request<{ department: Department }>(
      `/api/v1/admin/departments/${encodeURIComponent(name)}`,
      {
        method: 'PUT',
        headers: authHeaders(),
        body: JSON.stringify(body),
      },
    ),

  deleteDepartment: (name: string) =>
    request<{ message: string }>(
      `/api/v1/admin/departments/${encodeURIComponent(name)}`,
      { method: 'DELETE', headers: authHeaders() },
    ),
}
