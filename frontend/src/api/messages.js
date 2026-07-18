import { request } from './http'

export const listMessages = (sessionId) => request(`/sessions/${sessionId}/messages`)

export const sendMessage = (sessionId, content) =>
  request(`/sessions/${sessionId}/messages`, {
    method: 'POST',
    body: JSON.stringify({ content }),
  })
