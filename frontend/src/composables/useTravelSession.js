import { computed, ref } from 'vue'
import { createSession, deleteSession, listSessions } from '../api/sessions'
import { listMessages, streamMessage as streamMessageRequest } from '../api/messages'

// STUDENT TODO 6：完成前端消息状态
//
// 任务目标：理解 Vue 组合式 API 如何管理会话、消息、行程、加载和错误状态。
//
// 请完成或验证以下行为：
// 1. 发送消息时先展示用户消息，请求期间禁用发送按钮；
// 2. 请求成功后追加助手消息，并在有 plan 时更新 currentPlan；
// 3. 请求失败时展示错误，并移除没有真正发送成功的乐观消息；
// 4. 切换会话时重新加载对应历史消息和最近的行程；
// 5. 不要把不同会话的 messages 或 currentPlan 混用。
//
// 验收方式：分别测试发送、失败重试、会话切换和浏览器刷新。
export function useTravelSession() {
  const sessions = ref([])
  const activeSessionId = ref(null)
  const messages = ref([])
  const currentPlan = ref(null)
  const loading = ref(false)
  const activity = ref('')
  const booting = ref(true)
  const error = ref('')

  const activeSession = computed(() => sessions.value.find((item) => item.id === activeSessionId.value) || null)

  async function refreshSessions() {
    sessions.value = await listSessions()
  }

  async function selectSession(sessionId) {
    if (loading.value) return
    error.value = ''
    activity.value = ''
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
    activity.value = '正在分析你的旅行需求'
    try {
      let receivedMessage = false
      await streamMessageRequest(activeSessionId.value, content.trim(), (event) => {
        if (event.type === 'status') {
          activity.value = event.label || 'Agent 正在工作'
        } else if (event.type === 'message' && event.message) {
          const response = event.message
          receivedMessage = true
          if (!messages.value.some((message) => message.id === response.message_id)) {
            messages.value.push({
              id: response.message_id,
              role: 'assistant',
              content: response.content,
              response_type: response.type,
              plan: response.plan || null,
            })
          }
          if (response.plan) currentPlan.value = response.plan
        } else if (event.type === 'error') {
          throw new Error(event.message || 'Agent 暂时无法完成请求。')
        }
      })
      if (!receivedMessage) throw new Error('Agent 未返回有效响应。')
      await refreshSessions()
    } catch (requestError) {
      error.value = requestError.message
      messages.value = messages.value.filter((message) => message.id !== optimistic.id)
    } finally {
      loading.value = false
      activity.value = ''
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
    activity,
    booting,
    error,
    initialize,
    selectSession,
    createNewSession,
    sendMessage,
    removeSession,
  }
}
