import type { StepResponse } from './types'
import type { Locale } from '../types/emergency'

export interface VoiceResult { transcript: string; intent: string; confidence: number | null; no_speech?: boolean }

function audioFilename(audio: Blob): string {
  if (audio.type.includes('wav')) return 'voix.wav'
  if (audio.type.includes('mp4')) return 'voix.mp4'
  return 'voix.webm'
}

export async function detectUrgenceFromVoice(audio: Blob, locale: Locale): Promise<VoiceResult> {
  const form = new FormData()
  form.append('audio', audio, audioFilename(audio))
  form.append('language', locale)

  const res = await fetch('/api/voice/intent', {
    method: 'POST', body: form, signal: AbortSignal.timeout(25000),
  })
  if (!res.ok) throw new Error(`Erreur voix ${res.status}`)
  return res.json()
}

export async function speakText(text: string, locale: Locale, signal?: AbortSignal): Promise<Blob> {
  const timeout = AbortSignal.timeout(15000)
  const combined = signal ? AbortSignal.any([signal, timeout]) : timeout
  const res = await fetch('/api/voice/tts', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ text, language: locale }),
    signal: combined,
  })
  if (!res.ok) throw new Error(`Erreur TTS ${res.status}`)
  return res.blob()
}

export async function sendVoice(
  audio: Blob, locale: Locale, sessionId: string, kind: StepResponse['step_kind'],
): Promise<VoiceResult> {
  // réponse simulée, uniquement en développement
  if (import.meta.env.DEV && import.meta.env.VITE_MOCK_VOICE === 'true') {
    return { transcript: 'test', intent: kind === 'question' ? 'oui' : 'ok', confidence: 1 }
  }
  const form = new FormData()
  form.append('audio', audio, audioFilename(audio))
  form.append('locale', locale)
  form.append('context', 'reponse')
  form.append('session_id', sessionId)

  const res = await fetch('/api/voice/intent', {
    method: 'POST', body: form, signal: AbortSignal.timeout(10000),
  })
  if (!res.ok) throw new Error(`Erreur voix ${res.status}`)
  return res.json()
}