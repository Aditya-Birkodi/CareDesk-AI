export interface Doctor {
  id: string
  name: string
  specialty: string
  department: string
  bio: string
  symptoms?: string[]
  available_days: string[]
  slot_start: string
  slot_end: string
}

export interface Department {
  name: string
  description: string
  location: string
  hours: string
  phone: string
}

export interface FaqEntry {
  question: string
  answer: string
  keywords: string[]
}

export interface Appointment {
  id: string
  doctor_id: string
  doctor_name: string
  patient_name: string
  patient_phone: string
  appointment_at: string
  appointment_display: string
  status: string
  created_at: string
  created_display: string
}

export interface CallSession {
  id: string
  short_id: string
  started_at: string
  ended_at: string | null
  started_display: string | null
  ended_display: string | null
  turn_count: number
  active: boolean
}

export interface CallTurn {
  id: number
  session_id: string
  session_short: string
  user_text: string
  agent_text: string | null
  stt_seconds: number | null
  llm_seconds: number | null
  tts_seconds: number | null
  created_at: string
  created_display: string
}

export interface HospitalConfig {
  name: string
  opening_greeting: string
  timezone: string
}

export interface AdminStats {
  appointments: {
    scheduled: number
    cancelled: number
    today: number
    upcoming: number
  }
  calls: {
    total_sessions: number
    active_sessions: number
    total_turns: number
  }
}

export interface AdminUser {
  id: number
  email: string
  name: string
  created_at: string
  updated_at: string
}

export interface SlotStatus {
  datetime: string
  time_display: string
  available: boolean
  appointment_id: string | null
  patient_name: string | null
  patient_phone: string | null
}

export interface SlotSchedule {
  doctor_id: string
  doctor_name: string
  date: string
  weekday: string
  doctor_available: boolean
  slot_start: string
  slot_end: string
  slot_start_display: string
  slot_end_display: string
  slots: SlotStatus[]
  total_slots: number
  booked_count: number
  available_count: number
}

export const WEEKDAYS = [
  'monday',
  'tuesday',
  'wednesday',
  'thursday',
  'friday',
  'saturday',
  'sunday',
] as const

export type CallStatus =
  | 'idle'
  | 'connecting'
  | 'connected'
  | 'listening'
  | 'processing'
  | 'speaking'
  | 'ended'

export interface TranscriptMessage {
  id: string
  role: 'user' | 'agent'
  text: string
  streaming?: boolean
}

export interface LiveKitTokenResponse {
  token: string
  url: string
  room_name: string
  session_id: string
}
