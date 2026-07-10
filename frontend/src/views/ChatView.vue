<script setup lang="ts">
import { nextTick, ref, watch } from 'vue'
import { useChatStore } from '@/stores/chat'

const chat = useChatStore()
const input = ref('')
const listEl = ref<HTMLElement | null>(null)

async function submit() {
  const text = input.value
  input.value = ''
  await chat.send(text)
}

watch(
  () => chat.messages.length,
  async () => {
    await nextTick()
    if (listEl.value) listEl.value.scrollTop = listEl.value.scrollHeight
  },
)
</script>

<template>
  <div class="page">
    <div class="container chat-layout">
      <div class="card chat-panel">
        <div class="chat-header">
          <div>
            <h1 class="page-title">Text Chat</h1>
            <p class="page-subtitle">Same AI receptionist, text interface. Ask about doctors, book appointments, or hospital info.</p>
          </div>
          <button class="btn btn-ghost" @click="chat.reset()">New chat</button>
        </div>

        <div v-if="chat.error" class="error-banner">{{ chat.error }}</div>

        <div ref="listEl" class="messages">
          <div
            v-for="msg in chat.messages"
            :key="msg.id"
            class="msg"
            :class="msg.role"
          >
            <strong>{{ msg.role === 'user' ? 'You' : 'Receptionist' }}</strong>
            <p>{{ msg.text }}</p>
          </div>
          <div v-if="chat.loading" class="msg agent loading">
            <strong>Receptionist</strong>
            <p>Thinking…</p>
          </div>
          <div v-if="!chat.messages.length && !chat.loading" class="empty-state">
            Try: "What are your visiting hours?" or "I need a cardiologist appointment tomorrow"
          </div>
        </div>

        <form class="input-row" @submit.prevent="submit">
          <input
            v-model="input"
            type="text"
            placeholder="Type your message…"
            :disabled="chat.loading"
            autocomplete="off"
          />
          <button class="btn btn-primary" type="submit" :disabled="chat.loading || !input.trim()">
            Send
          </button>
        </form>
      </div>
    </div>
  </div>
</template>

<style scoped>
.chat-layout {
  max-width: 800px;
}

.chat-panel {
  display: flex;
  flex-direction: column;
  min-height: 70vh;
}

.chat-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 16px;
  margin-bottom: 16px;
}

.chat-header .page-subtitle {
  margin-bottom: 0;
}

.messages {
  flex: 1;
  overflow-y: auto;
  background: var(--bg);
  border-radius: var(--radius);
  padding: 16px;
  margin-bottom: 16px;
  min-height: 400px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.msg {
  padding: 12px 14px;
  border-radius: var(--radius);
  max-width: 90%;
}

.msg.user {
  align-self: flex-end;
  background: #1d2d3d;
}

.msg.agent {
  align-self: flex-start;
  background: var(--border);
}

.msg strong {
  display: block;
  font-size: 0.75rem;
  color: var(--text-muted);
  margin-bottom: 4px;
  text-transform: uppercase;
}

.msg p {
  margin: 0;
  line-height: 1.5;
}

.msg.loading p {
  color: var(--text-muted);
  font-style: italic;
}

.input-row {
  display: flex;
  gap: 10px;
}

.input-row input {
  flex: 1;
  padding: 12px 14px;
  background: var(--bg);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  color: var(--text);
}

.input-row input:focus {
  outline: none;
  border-color: var(--primary);
}
</style>
