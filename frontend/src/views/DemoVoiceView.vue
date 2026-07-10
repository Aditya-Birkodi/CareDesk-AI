<script setup lang="ts">
import { computed, ref } from 'vue'
import { useVoiceCall } from '@/composables/useVoiceCall'

const {
  status,
  messages,
  sessionId,
  inCall,
  micUnavailableReason,
  startCall,
  endCall,
} = useVoiceCall()

const localError = ref<string | null>(null)

const statusLabel = computed(() => {
  const labels: Record<string, string> = {
    idle: 'Ready',
    connecting: 'Connecting…',
    connected: 'Connected',
    listening: 'Listening',
    processing: 'Processing',
    speaking: 'Speaking',
    ended: 'Ended',
  }
  return labels[status.value] ?? status.value
})

async function onStart() {
  localError.value = null
  try {
    await startCall()
  } catch (e) {
    localError.value = e instanceof Error ? e.message : 'Failed to start'
    endCall()
  }
}
</script>

<template>
  <div class="demo">
    <header class="demo-header">
      <div class="demo-brand">
        <span class="logo">+</span>
        <div>
          <strong>SDM Hospital</strong>
          <span>AI Voice Receptionist — Demo</span>
        </div>
      </div>
      <a href="/" class="back-link">← Back to site</a>
    </header>

    <div class="demo-body">
      <div class="demo-card">
        <div v-if="micUnavailableReason() || localError" class="error-banner">
          {{ micUnavailableReason() ?? localError }}
        </div>

        <div class="status-ring" :class="status">
          <div class="status-inner">
            <span class="pulse" v-if="inCall && status === 'listening'" />
            {{ statusLabel }}
          </div>
        </div>

        <p class="hint">Click start, allow microphone, then speak naturally. Say "goodbye" to end.</p>

        <div class="transcript">
          <div
            v-for="msg in messages"
            :key="msg.id"
            class="msg"
            :class="msg.role"
          >
            {{ msg.text }}
          </div>
          <div v-if="!messages.length" class="empty">
            Your conversation will appear here…
          </div>
        </div>

        <div class="controls">
          <button class="btn-start" :disabled="inCall || !!micUnavailableReason()" @click="onStart">
            {{ inCall ? 'In call' : 'Start demo' }}
          </button>
          <button class="btn-end" :disabled="!inCall" @click="endCall">End</button>
        </div>

        <p v-if="sessionId" class="session">Session {{ sessionId.slice(0, 8) }}</p>
      </div>
    </div>
  </div>
</template>

<style scoped>
.demo {
  min-height: 100vh;
  background: radial-gradient(ellipse at top, #1a2a3a 0%, #0f1419 60%);
  display: flex;
  flex-direction: column;
}

.demo-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 20px 32px;
  border-bottom: 1px solid var(--border);
}

.demo-brand {
  display: flex;
  align-items: center;
  gap: 12px;
}

.demo-brand span {
  display: block;
  font-size: 0.8rem;
  color: var(--text-muted);
}

.logo {
  width: 44px;
  height: 44px;
  border-radius: 12px;
  background: linear-gradient(135deg, var(--primary), var(--success));
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1.5rem;
  font-weight: 700;
  color: white;
}

.back-link {
  color: var(--text-muted);
  font-size: 0.9rem;
  text-decoration: none;
}

.back-link:hover {
  color: var(--primary);
}

.demo-body {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 32px 24px;
}

.demo-card {
  width: 100%;
  max-width: 520px;
  background: var(--bg-elevated);
  border: 1px solid var(--border);
  border-radius: 20px;
  padding: 32px;
  box-shadow: var(--shadow);
}

.status-ring {
  width: 120px;
  height: 120px;
  border-radius: 50%;
  margin: 0 auto 20px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--border);
  transition: background 0.3s, box-shadow 0.3s;
}

.status-ring.listening {
  background: #0d3d2a;
  box-shadow: 0 0 0 8px rgba(0, 186, 124, 0.15);
}

.status-ring.processing {
  background: #3d2f0d;
  box-shadow: 0 0 0 8px rgba(255, 212, 0, 0.15);
}

.status-ring.speaking,
.status-ring.connected {
  background: #0d2d3d;
  box-shadow: 0 0 0 8px rgba(29, 155, 240, 0.15);
}

.status-inner {
  position: relative;
  font-weight: 700;
  font-size: 0.85rem;
  text-transform: uppercase;
  letter-spacing: 0.05em;
}

.pulse {
  position: absolute;
  inset: -40px;
  border-radius: 50%;
  border: 2px solid var(--success);
  animation: pulse 1.5s ease-out infinite;
}

@keyframes pulse {
  0% { transform: scale(0.8); opacity: 0.8; }
  100% { transform: scale(1.2); opacity: 0; }
}

.hint {
  text-align: center;
  color: var(--text-muted);
  font-size: 0.85rem;
  margin-bottom: 20px;
}

.transcript {
  height: 280px;
  overflow-y: auto;
  background: var(--bg);
  border-radius: 12px;
  padding: 16px;
  margin-bottom: 20px;
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.msg {
  max-width: 88%;
  padding: 10px 14px;
  border-radius: 12px;
  font-size: 0.92rem;
  line-height: 1.4;
}

.msg.user {
  align-self: flex-end;
  background: var(--primary);
  color: white;
}

.msg.agent {
  align-self: flex-start;
  background: var(--border);
}

.empty {
  color: var(--text-muted);
  text-align: center;
  margin: auto;
  font-size: 0.9rem;
}

.controls {
  display: flex;
  gap: 12px;
}

.controls button {
  flex: 1;
  padding: 14px;
  border: none;
  border-radius: 12px;
  font-weight: 600;
  font-size: 1rem;
  cursor: pointer;
}

.controls button:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

.btn-start {
  background: var(--success);
  color: white;
}

.btn-end {
  background: var(--danger);
  color: white;
}

.session {
  text-align: center;
  margin-top: 12px;
  font-size: 0.75rem;
  color: var(--text-muted);
}
</style>
