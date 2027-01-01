import { mockSendAnswer, mockStart } from './mock'
import type { Answer, StepResponse, UrgenceType } from './types'
import type { Locale } from '../types/emergency'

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

export function startSession(urgence: UrgenceType, locale: Locale = 'fr'): Promise<StepResponse> {
  if (USE_MOCK) return mockStart() // le mode simulé ne connaît que l'arrêt cardiaque
  return post<StepResponse>('/api/session/start', { urgence_type: urgence, locale })
}

export function sendAnswer(sessionId: string, answer: Answer): Promise<StepResponse> {
  if (USE_MOCK) return mockSendAnswer(answer)
  return post<StepResponse>('/api/chat/message', { session_id: sessionId, answer })
}