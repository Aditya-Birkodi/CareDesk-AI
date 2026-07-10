import { defineStore } from 'pinia'
import { ref } from 'vue'
import { api } from '@/services/api'

export interface ChatMessage {
  id: string
  role: 'user' | 'agent'
  text: string
}

export const useChatStore = defineStore('chat', () => {
  const messages = ref<ChatMessage[]>([])
  const sessionId = ref<string | null>(null)
  const loading = ref(false)
  const error = ref<string | null>(null)
  let counter = 0

  async function send(text: string) {
    const trimmed = text.trim()
    if (!trimmed || loading.value) return

    messages.value.push({ id: `c-${++counter}`, role: 'user', text: trimmed })
    loading.value = true
    error.value = null

    try {
      const res = await api.chat(trimmed, sessionId.value ?? undefined)
      sessionId.value = res.session_id
      messages.value.push({ id: `c-${++counter}`, role: 'agent', text: res.reply })
    } catch (e) {
      error.value = e instanceof Error ? e.message : 'Chat failed'
    } finally {
      loading.value = false
    }
  }

  function reset() {
    messages.value = []
    sessionId.value = null
    error.value = null
  }

  return { messages, sessionId, loading, error, send, reset }
})
