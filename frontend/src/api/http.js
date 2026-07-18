import { API_BASE_URL } from '../config'

export async function request(path, options = {}) {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    headers: {
      'Content-Type': 'application/json',
      ...(options.headers || {}),
    },
    ...options,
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

  if (response.status === 204) return null
  return response.json()
}
