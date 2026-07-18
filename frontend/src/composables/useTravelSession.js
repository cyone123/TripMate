import { computed, ref } from 'vue'
import { createSession, deleteSession, listSessions } from '../api/sessions'
import { listMessages, sendMessage as sendMessageRequest } from '../api/messages'

export function useTravelSession() {
  const sessions = ref([])
  const activeSessionId = ref(null)
  const messages = ref([])
  const currentPlan = ref(null)
  const loading = ref(false)
  const booting = ref(true)
  const error = ref('')

  const activeSession = computed(() => sessions.value.find((item) => item.id === activeSessionId.value) || null)

  async function refreshSessions() {
    sessions.value = await listSessions()
  }

  async function selectSession(sessionId) {
    if (loading.value) return
    error.value = ''
    activeSessionId.value = sessionId
    messages.value = await listMessages(sessionId)
    currentPlan.value = [...messages.value].reverse().find((message) => message.plan)?.plan || null
  }

  async function createNewSession() {
    error.value = ''
    const created = await createSession()
    sessions.value = [created, ...sessions.value]
    await selectSession(created.id)
  }

  async function sendMessage(content) {
    if (!activeSessionId.value || !content.trim() || loading.value) return
    error.value = ''
    const optimistic = {
      id: `local-${Date.now()}`,
      role: 'user',
      content: content.trim(),
      response_type: null,
    }
    messages.value.push(optimistic)
    loading.value = true
    try {
      const response = await sendMessageRequest(activeSessionId.value, content.trim())
      messages.value.push({
        id: response.message_id,
        role: 'assistant',
        content: response.content,
        response_type: response.type,
      })
      if (response.plan) currentPlan.value = response.plan
      await refreshSessions()
    } catch (requestError) {
      error.value = requestError.message
      messages.value = messages.value.filter((message) => message.id !== optimistic.id)
    } finally {
      loading.value = false
    }
  }

  async function removeSession(sessionId) {
    if (loading.value) return
    await deleteSession(sessionId)
    sessions.value = sessions.value.filter((session) => session.id !== sessionId)
    if (activeSessionId.value === sessionId) {
      activeSessionId.value = null
      messages.value = []
      currentPlan.value = null
      if (sessions.value.length) await selectSession(sessions.value[0].id)
      else await createNewSession()
    }
  }

  async function initialize() {
    booting.value = true
    error.value = ''
    try {
      await refreshSessions()
      if (sessions.value.length) await selectSession(sessions.value[0].id)
      else await createNewSession()
    } catch (requestError) {
      error.value = requestError.message
    } finally {
      booting.value = false
    }
  }

  return {
    sessions,
    activeSession,
    activeSessionId,
    messages,
    currentPlan,
    loading,
    booting,
    error,
    initialize,
    selectSession,
    createNewSession,
    sendMessage,
    removeSession,
  }
}
