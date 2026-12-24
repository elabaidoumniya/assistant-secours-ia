import { mockSendAnswer, mockStart } from './mock'
import type { Answer, StepResponse } from './types'

// VITE_MOCK=true : l'interface fonctionne sans backend (voir .env.development).
const USE_MOCK = import.meta.env.VITE_MOCK === 'true'

async function post<T>(url: string, body: unknown): Promise<T> {
  const response = await fetch(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
  if (!response.ok) throw new Error(`Erreur ${response.status}`)
  return (await response.json()) as T
}

export function startSession(): Promise<StepResponse> {
  if (USE_MOCK) return mockStart()
  return post<StepResponse>('/api/session/start', {})
}

export function sendAnswer(sessionId: string, answer: Answer): Promise<StepResponse> {
  if (USE_MOCK) return mockSendAnswer(answer)
  return post<StepResponse>('/api/chat/message', { session_id: sessionId, answer })
}