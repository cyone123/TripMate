import { request } from './http'
import { API_BASE_URL } from '../config'

export const listMessages = (sessionId) => request(`/sessions/${sessionId}/messages`)

export const sendMessage = (sessionId, content) =>
  request(`/sessions/${sessionId}/messages`, {
    method: 'POST',
    body: JSON.stringify({ content }),
  })

export async function streamMessage(sessionId, content, onEvent) {
  const response = await fetch(`${API_BASE_URL}/sessions/${sessionId}/messages/stream`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Accept: 'text/event-stream',
    },
    body: JSON.stringify({ content }),
  })
  if (!response.ok) {
    let detail = '请求失败，请稍后重试。'
    try {
      const payload = await response.json()
      detail = payload?.detail?.message || payload?.detail || detail
    } catch {
      // Keep the friendly fallback when the server returns a non-JSON error.
    }
    throw new Error(detail)
  }
  if (!response.body) throw new Error('浏览器不支持流式响应。')

  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''
  const consume = (chunk) => {
    buffer += chunk
    const blocks = buffer.split(/\r?\n\r?\n/)
    buffer = blocks.pop() || ''
    for (const block of blocks) {
      const data = block
        .split(/\r?\n/)
        .filter((line) => line.startsWith('data:'))
        .map((line) => line.slice(5).trimStart())
        .join('\n')
      if (data) onEvent(JSON.parse(data))
    }
  }
  while (true) {
    const { value, done } = await reader.read()
    if (done) break
    consume(decoder.decode(value, { stream: true }))
  }
  consume(decoder.decode())
  if (buffer.trim()) {
    const data = buffer.split(/\r?\n/).find((line) => line.startsWith('data:'))?.slice(5).trimStart()
    if (data) onEvent(JSON.parse(data))
  }
}
