import { onUnmounted, ref } from 'vue'
import { Room, RoomEvent, Track } from 'livekit-client'
import { api } from '@/services/api'
import type { CallStatus, TranscriptMessage } from '@/types'

export function useVoiceCall() {
  const status = ref<CallStatus>('idle')
  const messages = ref<TranscriptMessage[]>([])
  const error = ref<string | null>(null)
  const sessionId = ref<string | null>(null)
  const inCall = ref(false)

  let room: Room | null = null
  let msgCounter = 0
  const streamingIds = new Map<string, string>()

  function nextId() {
    return `msg-${++msgCounter}`
  }

  function micUnavailableReason(): string | null {
    if (!window.isSecureContext && !['localhost', '127.0.0.1'].includes(window.location.hostname)) {
      return 'Microphone requires HTTPS or localhost.'
    }
    if (!navigator.mediaDevices?.getUserMedia) {
      return 'Microphone API not available in this browser.'
    }
    return null
  }

  function addMessage(role: 'user' | 'agent', text: string, streaming = false) {
    const id = nextId()
    messages.value.push({ id, role, text, streaming })
    return id
  }

  function upsertTranscript(participantId: string, role: 'user' | 'agent', text: string, isFinal: boolean) {
    const key = `${participantId}-${role}`
    let msgId = streamingIds.get(key)
    if (!msgId) {
      msgId = addMessage(role, text, !isFinal)
      streamingIds.set(key, msgId)
    } else {
      const msg = messages.value.find((m: TranscriptMessage) => m.id === msgId)
      if (msg) {
        msg.text = text
        msg.streaming = !isFinal
      }
    }
    if (isFinal) {
      streamingIds.delete(key)
    }
  }

  function attachAgentAudio(track: Track) {
    const el = track.attach()
    el.id = 'livekit-agent-audio'
    document.body.appendChild(el)
  }

  function cleanup() {
    streamingIds.clear()
    document.getElementById('livekit-agent-audio')?.remove()
    if (room) {
      room.removeAllListeners()
      room.disconnect()
      room = null
    }
    inCall.value = false
    status.value = 'idle'
  }

  async function startCall() {
    error.value = null
    messages.value = []
    status.value = 'connecting'

    const micReason = micUnavailableReason()
    if (micReason) throw new Error(micReason)

    const { token, url, session_id } = await api.fetchLiveKitToken()
    sessionId.value = session_id

    room = new Room()

    room.on(RoomEvent.TrackSubscribed, (track, _pub, participant) => {
      if (track.kind === Track.Kind.Audio && participant.identity !== room!.localParticipant.identity) {
        attachAgentAudio(track)
        status.value = 'listening'
      }
    })

    room.on(RoomEvent.TranscriptionReceived, (segments, participant) => {
      if (!participant) return
      const isLocal = participant.identity === room!.localParticipant.identity
      const role = isLocal ? 'user' : 'agent'
      for (const segment of segments) {
        if (!segment.text.trim()) continue
        upsertTranscript(participant.identity, role, segment.text, segment.final)
        if (role === 'user' && !segment.final) {
          status.value = 'listening'
        } else if (role === 'user' && segment.final) {
          status.value = 'processing'
        } else if (role === 'agent') {
          status.value = segment.final ? 'listening' : 'speaking'
        }
      }
    })

    room.on(RoomEvent.Disconnected, () => {
      status.value = 'ended'
      cleanup()
    })

    try {
      await room.connect(url, token)
      status.value = 'connected'
      await room.localParticipant.setMicrophoneEnabled(true)
      inCall.value = true
      status.value = 'listening'
    } catch (e) {
      cleanup()
      throw e instanceof Error ? e : new Error('Failed to connect to LiveKit room')
    }
  }

  function endCall() {
    status.value = 'ended'
    cleanup()
  }

  onUnmounted(() => cleanup())

  return {
    status,
    messages,
    error,
    sessionId,
    inCall,
    micUnavailableReason,
    startCall,
    endCall,
  }
}
