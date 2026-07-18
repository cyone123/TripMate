import { request } from './http'

export const listSessions = () => request('/sessions')

export const createSession = (title = '新的旅行计划') =>
  request('/sessions', {
    method: 'POST',
    body: JSON.stringify({ title }),
  })

export const getSession = (sessionId) => request(`/sessions/${sessionId}`)

export const deleteSession = (sessionId) =>
  request(`/sessions/${sessionId}`, {
    method: 'DELETE',
  })
