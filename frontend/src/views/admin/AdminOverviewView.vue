<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { RouterLink } from 'vue-router'
import StatCard from '@/components/StatCard.vue'
import { api } from '@/services/api'
import { useAuthStore } from '@/stores/auth'
import type { AdminStats, Appointment, CallSession, CallTurn } from '@/types'

const auth = useAuthStore()
const stats = ref<AdminStats | null>(null)
const appointments = ref<Appointment[]>([])
const sessions = ref<CallSession[]>([])
const turns = ref<CallTurn[]>([])
const loading = ref(false)
const error = ref<string | null>(null)
const lastUpdated = ref<string | null>(null)
const statusFilter = ref('')
const selectedSession = ref<string | null>(null)
const collapsedSessions = ref<Set<string>>(new Set())
let timer: ReturnType<typeof setInterval>

interface ConversationGroup {
  sessionId: string
  shortId: string
  startedDisplay: string | null
  active: boolean
  turns: CallTurn[]
}

const conversationGroups = computed((): ConversationGroup[] => {
  const sessionMap = new Map(sessions.value.map((s) => [s.id, s]))
  const grouped = new Map<string, CallTurn[]>()

  const sourceTurns = selectedSession.value
    ? turns.value.filter((t) => t.session_id === selectedSession.value)
    : turns.value

  for (const t of sourceTurns) {
    const list = grouped.get(t.session_id) ?? []
    list.push(t)
    grouped.set(t.session_id, list)
  }

  const groups: ConversationGroup[] = []
  for (const [sessionId, sessionTurns] of grouped) {
    const session = sessionMap.get(sessionId)
    groups.push({
      sessionId,
      shortId: session?.short_id ?? sessionTurns[0]?.session_short ?? sessionId.slice(0, 8),
      startedDisplay: session?.started_display ?? sessionTurns[0]?.created_display ?? null,
      active: session?.active ?? false,
      turns: [...sessionTurns].sort((a, b) => a.id - b.id),
    })
  }

  return groups.sort((a, b) => {
    const sa = sessionMap.get(a.sessionId)?.started_at ?? ''
    const sb = sessionMap.get(b.sessionId)?.started_at ?? ''
    return sb.localeCompare(sa)
  })
})

const totalVisibleTurns = computed(() =>
  conversationGroups.value.reduce((sum, g) => sum + g.turns.length, 0),
)

const quickLinks = [
  { to: '/admin/doctors', label: 'Doctors', icon: '👨‍⚕️' },
  { to: '/admin/slots', label: 'Time Slots', icon: '🕐' },
  { to: '/admin/availability', label: 'Availability', icon: '📅' },
  { to: '/admin/departments', label: 'Departments', icon: '🏥' },
]

const greeting = computed(() => {
  const hour = new Date().getHours()
  if (hour < 12) return 'Good morning'
  if (hour < 17) return 'Good afternoon'
  return 'Good evening'
})

const firstName = computed(() => {
  const name = auth.admin?.name ?? 'Admin'
  return name.split(' ')[0]
})

function initials(name: string) {
  return name
    .split(' ')
    .map((n) => n[0])
    .join('')
    .slice(0, 2)
    .toUpperCase()
}

function fmtTiming(stt: number | null, llm: number | null, tts: number | null) {
  const parts: string[] = []
  if (stt != null) parts.push(`STT ${stt.toFixed(1)}s`)
  if (llm != null) parts.push(`LLM ${llm.toFixed(1)}s`)
  if (tts != null) parts.push(`TTS ${tts.toFixed(1)}s`)
  return parts.join(' · ')
}

async function refresh() {
  loading.value = true
  error.value = null
  try {
    const [s, a, c] = await Promise.all([
      api.adminStats(),
      api.adminAppointments(statusFilter.value || undefined),
      api.adminCalls(),
    ])
    stats.value = s
    appointments.value = a.appointments
    sessions.value = c.sessions
    turns.value = c.turns
    lastUpdated.value = new Date().toLocaleTimeString()
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'Failed to load'
  } finally {
    loading.value = false
  }
}

function selectSession(id: string) {
  if (selectedSession.value === id) {
    selectedSession.value = null
  } else {
    selectedSession.value = id
    collapsedSessions.value.delete(id)
    requestAnimationFrame(() => {
      document.getElementById(`session-chat-${id}`)?.scrollIntoView({ behavior: 'smooth', block: 'start' })
    })
  }
}

function clearSessionFilter() {
  selectedSession.value = null
}

function toggleSessionCollapse(sessionId: string) {
  const next = new Set(collapsedSessions.value)
  if (next.has(sessionId)) next.delete(sessionId)
  else next.add(sessionId)
  collapsedSessions.value = next
}

function isCollapsed(sessionId: string) {
  return collapsedSessions.value.has(sessionId)
}

onMounted(() => {
  refresh()
  timer = setInterval(refresh, 15000)
})
onUnmounted(() => clearInterval(timer))
</script>

<template>
  <div class="overview" :class="{ loading }">
    <header class="hero">
      <div class="hero-content">
        <p class="hero-eyebrow">
          <span class="live-dot" />
          Live dashboard · auto-refreshes every 15s
        </p>
        <h1>{{ greeting }}, {{ firstName }}</h1>
        <p class="hero-sub">
          Monitor appointments, voice calls, and AI receptionist activity across SDM Hospital.
        </p>
        <div class="quick-links">
          <RouterLink
            v-for="link in quickLinks"
            :key="link.to"
            :to="link.to"
            class="quick-link"
          >
            <span>{{ link.icon }}</span>
            {{ link.label }}
          </RouterLink>
        </div>
      </div>
      <div class="hero-actions">
        <span v-if="lastUpdated" class="updated">
          <span class="live-dot small" />
          Updated {{ lastUpdated }}
        </span>
        <button class="btn btn-primary refresh-btn" :disabled="loading" @click="refresh">
          {{ loading ? 'Refreshing…' : 'Refresh now' }}
        </button>
      </div>
    </header>

    <div v-if="error" class="error-banner">{{ error }}</div>

    <template v-if="stats">
      <section class="stats-section">
        <div class="section-head">
          <h2>Appointments</h2>
          <span class="section-tag">Booking pipeline</span>
        </div>
        <div class="stats-grid appointments">
          <StatCard
            label="Scheduled"
            :value="stats.appointments.scheduled"
            tone="green"
            icon="✓"
            subtitle="Active bookings"
          />
          <StatCard
            label="Today"
            :value="stats.appointments.today"
            tone="blue"
            icon="📆"
            subtitle="On today's calendar"
          />
          <StatCard
            label="Upcoming"
            :value="stats.appointments.upcoming"
            tone="yellow"
            icon="⏭"
            subtitle="Future visits"
          />
          <StatCard
            label="Cancelled"
            :value="stats.appointments.cancelled"
            tone="red"
            icon="✕"
            subtitle="No-shows & cancellations"
          />
        </div>
      </section>

      <section class="stats-section">
        <div class="section-head">
          <h2>Voice activity</h2>
          <span class="section-tag">AI receptionist</span>
        </div>
        <div class="stats-grid calls">
          <StatCard
            label="Call sessions"
            :value="stats.calls.total_sessions"
            icon="📞"
            subtitle="All-time sessions"
          />
          <StatCard
            label="Active calls"
            :value="stats.calls.active_sessions"
            tone="blue"
            icon="🔴"
            subtitle="In progress now"
          />
          <StatCard
            label="Total turns"
            :value="stats.calls.total_turns"
            icon="💬"
            subtitle="Conversation exchanges"
          />
        </div>
      </section>
    </template>

    <div v-else-if="loading" class="stats-skeleton">
      <div v-for="n in 7" :key="n" class="skeleton-card" />
    </div>

    <div class="grid-2 panels">
      <section class="card panel">
        <div class="panel-head">
          <div class="panel-title">
            <span class="panel-icon">📋</span>
            <div>
              <h2>Appointments</h2>
              <p>{{ appointments.length }} record{{ appointments.length === 1 ? '' : 's' }}</p>
            </div>
          </div>
          <select v-model="statusFilter" class="filter-select" @change="refresh">
            <option value="">All statuses</option>
            <option value="scheduled">Scheduled</option>
            <option value="cancelled">Cancelled</option>
          </select>
        </div>
        <div class="panel-body">
          <table v-if="appointments.length">
            <thead>
              <tr>
                <th>Patient</th>
                <th>Doctor</th>
                <th>When</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="a in appointments" :key="a.id">
                <td>
                  <div class="cell-patient">
                    <span class="avatar">{{ initials(a.patient_name) }}</span>
                    <div>
                      <strong>{{ a.patient_name }}</strong>
                      <code class="appt-id">{{ a.id }}</code>
                    </div>
                  </div>
                </td>
                <td>{{ a.doctor_name }}</td>
                <td class="when">{{ a.appointment_display }}</td>
                <td>
                  <span class="badge" :class="`badge-${a.status}`">{{ a.status }}</span>
                </td>
              </tr>
            </tbody>
          </table>
          <div v-else class="empty-state">
            <span class="empty-icon">📭</span>
            <p>No appointments yet</p>
            <RouterLink to="/admin/slots" class="empty-link">View time slots →</RouterLink>
          </div>
        </div>
      </section>

      <section class="card panel">
        <div class="panel-head">
          <div class="panel-title">
            <span class="panel-icon">🎙</span>
            <div>
              <h2>Call sessions</h2>
              <p>{{ sessions.length }} session{{ sessions.length === 1 ? '' : 's' }}</p>
            </div>
          </div>
        </div>
        <div class="panel-body">
          <table v-if="sessions.length">
            <thead>
              <tr>
                <th>Session</th>
                <th>Started</th>
                <th>Turns</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              <tr
                v-for="s in sessions"
                :key="s.id"
                class="clickable"
                :class="{ selected: selectedSession === s.id }"
                @click="selectSession(s.id)"
              >
                <td><code class="session-id">{{ s.short_id }}</code></td>
                <td class="when">{{ s.started_display ?? '—' }}</td>
                <td>
                  <span class="turn-count">{{ s.turn_count }}</span>
                </td>
                <td>
                  <span class="badge" :class="s.active ? 'badge-active' : 'badge-ended'">
                    <span v-if="s.active" class="live-dot tiny" />
                    {{ s.active ? 'active' : 'ended' }}
                  </span>
                </td>
              </tr>
            </tbody>
          </table>
          <div v-else class="empty-state">
            <span class="empty-icon">📞</span>
            <p>No voice calls yet</p>
            <RouterLink to="/demo" class="empty-link">Try the voice demo →</RouterLink>
          </div>
        </div>
      </section>
    </div>

    <section class="card panel turns-panel">
      <div class="panel-head">
        <div class="panel-title">
          <span class="panel-icon">💬</span>
          <div>
            <h2>Conversation turns</h2>
            <p>
              {{ conversationGroups.length }} session{{ conversationGroups.length === 1 ? '' : 's' }}
              · {{ totalVisibleTurns }} turn{{ totalVisibleTurns === 1 ? '' : 's' }}
              <template v-if="selectedSession"> · filtered</template>
            </p>
          </div>
        </div>
        <button
          v-if="selectedSession"
          class="btn btn-ghost btn-sm"
          @click="clearSessionFilter"
        >
          Show all sessions
        </button>
      </div>
      <div class="panel-body turns-body">
        <div v-if="conversationGroups.length" class="session-chats">
          <section
            v-for="group in conversationGroups"
            :id="`session-chat-${group.sessionId}`"
            :key="group.sessionId"
            class="session-chat"
            :class="{ highlighted: selectedSession === group.sessionId, collapsed: isCollapsed(group.sessionId) }"
          >
            <button
              type="button"
              class="session-chat-header"
              @click="toggleSessionCollapse(group.sessionId)"
            >
              <div class="session-chat-title">
                <span class="session-chat-icon">🎙</span>
                <div>
                  <strong>Session {{ group.shortId }}</strong>
                  <span class="session-chat-meta">
                    {{ group.startedDisplay ?? 'Unknown start' }}
                    · {{ group.turns.length }} turn{{ group.turns.length === 1 ? '' : 's' }}
                  </span>
                </div>
              </div>
              <div class="session-chat-actions">
                <span class="badge" :class="group.active ? 'badge-active' : 'badge-ended'">
                  <span v-if="group.active" class="live-dot tiny" />
                  {{ group.active ? 'active' : 'ended' }}
                </span>
                <span class="collapse-icon">{{ isCollapsed(group.sessionId) ? '▸' : '▾' }}</span>
              </div>
            </button>

            <div v-show="!isCollapsed(group.sessionId)" class="session-chat-body">
              <article v-for="t in group.turns" :key="t.id" class="turn">
                <div class="turn-meta">
                  <span class="turn-time">{{ t.created_display }}</span>
                  <span
                    v-if="fmtTiming(t.stt_seconds, t.llm_seconds, t.tts_seconds)"
                    class="turn-timing"
                  >
                    {{ fmtTiming(t.stt_seconds, t.llm_seconds, t.tts_seconds) }}
                  </span>
                </div>
                <div class="bubble user-bubble">
                  <span class="bubble-label">Caller</span>
                  {{ t.user_text }}
                </div>
                <div v-if="t.agent_text" class="bubble agent-bubble">
                  <span class="bubble-label">Agent</span>
                  {{ t.agent_text }}
                </div>
              </article>
            </div>
          </section>
        </div>
        <div v-else class="empty-state">
          <span class="empty-icon">💬</span>
          <p>No conversation turns yet</p>
        </div>
      </div>
    </section>
  </div>
</template>

<style scoped>
.overview {
  max-width: 1280px;
}

.overview.loading .hero {
  opacity: 0.92;
}

/* Hero */
.hero {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 24px;
  flex-wrap: wrap;
  margin-bottom: 32px;
  padding: 28px 32px;
  border-radius: var(--radius-lg);
  background: linear-gradient(135deg, #1a2a3a 0%, #1a1f26 50%, #152028 100%);
  border: 1px solid #2a3d4d;
  position: relative;
  overflow: hidden;
}

.hero::after {
  content: '';
  position: absolute;
  top: -40%;
  right: -10%;
  width: 320px;
  height: 320px;
  background: radial-gradient(circle, rgba(29, 155, 240, 0.12) 0%, transparent 70%);
  pointer-events: none;
}

.hero-content {
  position: relative;
  z-index: 1;
}

.hero-eyebrow {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 0.8rem;
  color: var(--text-muted);
  margin-bottom: 8px;
}

.hero h1 {
  font-size: 1.85rem;
  font-weight: 800;
  letter-spacing: -0.02em;
  margin-bottom: 8px;
}

.hero-sub {
  color: var(--text-muted);
  font-size: 0.95rem;
  max-width: 520px;
  line-height: 1.6;
  margin-bottom: 20px;
}

.quick-links {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.quick-link {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 8px 14px;
  background: rgba(255, 255, 255, 0.04);
  border: 1px solid var(--border);
  border-radius: 999px;
  font-size: 0.82rem;
  font-weight: 500;
  color: var(--text);
  text-decoration: none;
  transition: background 0.15s, border-color 0.15s;
}

.quick-link:hover {
  background: rgba(29, 155, 240, 0.1);
  border-color: var(--primary);
  text-decoration: none;
}

.hero-actions {
  position: relative;
  z-index: 1;
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 10px;
}

.updated {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 0.8rem;
  color: var(--text-muted);
}

.refresh-btn {
  min-width: 130px;
}

.live-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--success);
  box-shadow: 0 0 0 0 rgba(0, 186, 124, 0.5);
  animation: pulse 2s infinite;
  flex-shrink: 0;
}

.live-dot.small {
  width: 6px;
  height: 6px;
}

.live-dot.tiny {
  width: 5px;
  height: 5px;
  display: inline-block;
  vertical-align: middle;
  margin-right: 4px;
}

@keyframes pulse {
  0%, 100% { box-shadow: 0 0 0 0 rgba(0, 186, 124, 0.4); }
  50% { box-shadow: 0 0 0 6px rgba(0, 186, 124, 0); }
}

/* Stats sections */
.stats-section {
  margin-bottom: 28px;
}

.section-head {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 14px;
}

.section-head h2 {
  font-size: 1rem;
  font-weight: 700;
}

.section-tag {
  font-size: 0.7rem;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: var(--text-muted);
  background: var(--bg-elevated);
  border: 1px solid var(--border);
  padding: 3px 10px;
  border-radius: 999px;
}

.stats-grid {
  display: grid;
  gap: 14px;
}

.stats-grid.appointments {
  grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
}

.stats-grid.calls {
  grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
}

.stats-skeleton {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
  gap: 14px;
  margin-bottom: 28px;
}

.skeleton-card {
  height: 100px;
  border-radius: var(--radius-lg);
  background: linear-gradient(90deg, var(--bg-elevated) 25%, #222830 50%, var(--bg-elevated) 75%);
  background-size: 200% 100%;
  animation: shimmer 1.5s infinite;
}

@keyframes shimmer {
  0% { background-position: 200% 0; }
  100% { background-position: -200% 0; }
}

/* Panels */
.panels {
  margin-bottom: 24px;
}

.panel {
  padding: 0;
  overflow: hidden;
}

.panel-head {
  padding: 18px 20px;
  border-bottom: 1px solid var(--border);
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  background: rgba(0, 0, 0, 0.15);
}

.panel-title {
  display: flex;
  align-items: center;
  gap: 12px;
}

.panel-icon {
  font-size: 1.4rem;
  width: 40px;
  height: 40px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--bg);
  border-radius: 10px;
  border: 1px solid var(--border);
}

.panel-title h2 {
  font-size: 0.95rem;
  font-weight: 700;
}

.panel-title p {
  font-size: 0.75rem;
  color: var(--text-muted);
  margin-top: 1px;
}

.filter-select {
  padding: 8px 12px;
  background: var(--bg);
  border: 1px solid var(--border);
  border-radius: 8px;
  color: var(--text);
  font-size: 0.82rem;
}

.panel-body {
  max-height: 380px;
  overflow: auto;
}

.cell-patient {
  display: flex;
  align-items: center;
  gap: 10px;
}

.avatar {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  background: linear-gradient(135deg, #1d3d5c, #1d9bf0);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 0.65rem;
  font-weight: 700;
  flex-shrink: 0;
}

.cell-patient strong {
  display: block;
  font-size: 0.88rem;
}

.appt-id,
.session-id {
  font-size: 0.68rem;
  color: var(--text-muted);
}

.when {
  font-size: 0.82rem;
  color: var(--text-muted);
  white-space: nowrap;
}

.turn-count {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 24px;
  height: 24px;
  padding: 0 6px;
  background: var(--bg);
  border-radius: 6px;
  font-size: 0.8rem;
  font-weight: 600;
}

.clickable {
  cursor: pointer;
  transition: background 0.1s;
}

.clickable.selected td {
  background: #1d2d3d;
}

.badge-active {
  display: inline-flex;
  align-items: center;
}

/* Conversation turns */
.turns-panel .panel-body {
  max-height: 560px;
}

.session-chats {
  padding: 16px 20px;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.session-chat {
  border: 1px solid var(--border);
  border-radius: var(--radius-lg);
  overflow: hidden;
  background: var(--bg);
  scroll-margin-top: 12px;
  transition: border-color 0.2s, box-shadow 0.2s;
}

.session-chat.highlighted {
  border-color: var(--primary);
  box-shadow: 0 0 0 1px rgba(29, 155, 240, 0.25);
}

.session-chat-header {
  width: 100%;
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  padding: 14px 16px;
  background: rgba(0, 0, 0, 0.2);
  border: none;
  border-bottom: 1px solid var(--border);
  color: var(--text);
  cursor: pointer;
  text-align: left;
  transition: background 0.15s;
}

.session-chat.collapsed .session-chat-header {
  border-bottom: none;
}

.session-chat-header:hover {
  background: rgba(29, 155, 240, 0.06);
}

.session-chat-title {
  display: flex;
  align-items: center;
  gap: 12px;
}

.session-chat-icon {
  width: 36px;
  height: 36px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--bg-elevated);
  border: 1px solid var(--border);
  border-radius: 10px;
  font-size: 1rem;
}

.session-chat-title strong {
  display: block;
  font-size: 0.9rem;
}

.session-chat-meta {
  display: block;
  font-size: 0.75rem;
  color: var(--text-muted);
  margin-top: 2px;
}

.session-chat-actions {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-shrink: 0;
}

.collapse-icon {
  color: var(--text-muted);
  font-size: 0.85rem;
}

.session-chat-body {
  padding: 16px;
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.turn-meta {
  display: flex;
  gap: 12px;
  font-size: 0.72rem;
  color: var(--text-muted);
  margin-bottom: 8px;
}

.turn-timing {
  color: #5a8aaa;
}

.bubble {
  padding: 12px 16px;
  border-radius: 12px;
  font-size: 0.88rem;
  line-height: 1.5;
  max-width: 85%;
}

.bubble-label {
  display: block;
  font-size: 0.65rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  margin-bottom: 4px;
  opacity: 0.7;
}

.user-bubble {
  background: #1d2d3d;
  border: 1px solid #2a4a5c;
  margin-bottom: 8px;
}

.agent-bubble {
  background: #0d2d1a;
  border: 1px solid #0d3d2a;
  margin-left: auto;
}

/* Empty states */
.empty-state {
  padding: 48px 24px;
  text-align: center;
  color: var(--text-muted);
}

.empty-icon {
  font-size: 2rem;
  display: block;
  margin-bottom: 10px;
  opacity: 0.6;
}

.empty-link {
  display: inline-block;
  margin-top: 10px;
  font-size: 0.85rem;
  font-weight: 500;
}

.btn-sm {
  padding: 6px 14px;
  font-size: 0.8rem;
}

@media (max-width: 640px) {
  .hero {
    padding: 20px;
  }

  .hero h1 {
    font-size: 1.4rem;
  }

  .hero-actions {
    width: 100%;
    align-items: stretch;
  }

  .refresh-btn {
    width: 100%;
  }

  .bubble {
    max-width: 100%;
  }
}
</style>
