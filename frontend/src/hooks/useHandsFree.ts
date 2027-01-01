import { useEffect, useRef, useState } from 'react'

const SEUIL = 0.03
const SILENCE_MS = 1200
const MAX_MS = 8000
const TARGET_RATE = 16000
const MIN_SAMPLES = TARGET_RATE * 0.25 // ignore les clics/bruits très brefs (< 250 ms)

function encodeWav16k(chunks: Float32Array[], sourceRate: number): Blob {
  const totalLength = chunks.reduce((sum, c) => sum + c.length, 0)
  const merged = new Float32Array(totalLength)
  let offset = 0
  for (const chunk of chunks) {
    merged.set(chunk, offset)
    offset += chunk.length
  }

  // Rééchantillonnage linéaire propre vers 16 kHz mono (format natif de Faster-Whisper).
  const ratio = sourceRate / TARGET_RATE
  const outLength = Math.max(1, Math.floor(merged.length / ratio))
  const buffer = new ArrayBuffer(44 + outLength * 2)
  const view = new DataView(buffer)

  const writeStr = (pos: number, text: string) => {
    for (let i = 0; i < text.length; i++) view.setUint8(pos + i, text.charCodeAt(i))
  }

  writeStr(0, 'RIFF')
  view.setUint32(4, 36 + outLength * 2, true)
  writeStr(8, 'WAVE')
  writeStr(12, 'fmt ')
  view.setUint32(16, 16, true) // PCM
  view.setUint16(20, 1, true) // format non compressé
  view.setUint16(22, 1, true) // mono
  view.setUint32(24, TARGET_RATE, true)
  view.setUint32(28, TARGET_RATE * 2, true) // byte rate
  view.setUint16(32, 2, true) // block align
  view.setUint16(34, 16, true) // 16-bit
  writeStr(36, 'data')
  view.setUint32(40, outLength * 2, true)

  for (let i = 0; i < outLength; i++) {
    const start = Math.floor(i * ratio)
    const end = Math.min(merged.length, Math.floor((i + 1) * ratio))
    let sum = 0
    let count = 0
    for (let j = start; j < end; j++) {
      sum += merged[j]
      count++
    }
    const sample = count > 0 ? sum / count : merged[Math.min(start, merged.length - 1)]
    const clamped = Math.max(-1, Math.min(1, sample))
    view.setInt16(44 + i * 2, clamped < 0 ? clamped * 0x8000 : clamped * 0x7fff, true)
  }

  return new Blob([buffer], { type: 'audio/wav' })
}

export function useHandsFree(onAudio: (audio: Blob) => void, paused: boolean) {
  const [stream, setStream] = useState<MediaStream | null>(null)
  const [error, setError] = useState(false)
  const callback = useRef(onAudio)
  const pending = useRef(false)
  const wanted = useRef(true)

  useEffect(() => { callback.current = onAudio })
  useEffect(() => {
    wanted.current = true
    return () => { wanted.current = false }
  }, [])
  useEffect(() => () => stream?.getTracks().forEach(t => t.stop()), [stream])

  async function enable() {
    if (pending.current) return
    pending.current = true
    wanted.current = true
    setError(false)
    try {
      const s = await navigator.mediaDevices.getUserMedia({
        audio: { echoCancellation: true, noiseSuppression: true },
      })
      if (!wanted.current) return s.getTracks().forEach(t => t.stop())
      s.getAudioTracks()[0].onended = () => setStream(null)
      setStream(s)
    } catch {
      setError(true)
    } finally {
      pending.current = false
    }
  }

  function disable() {
    wanted.current = false
    setStream(null)
  }

  useEffect(() => {
    if (!stream || paused) return
    const ctx = new AudioContext()
    const source = ctx.createMediaStreamSource(stream)
    // Capture PCM directe -> WAV 16 kHz mono (évite les erreurs de décodage WebM/Opus dans Docker).
    const processor = ctx.createScriptProcessor(4096, 1, 1)
    const silenceGain = ctx.createGain()
    silenceGain.gain.value = 0

    let chunks: Float32Array[] = []
    let start = Date.now()
    let lastVoice = start
    let spoke = false
    let emitted = false

    const resetSegment = () => {
      chunks = []
      start = lastVoice = Date.now()
      spoke = false
    }

    processor.onaudioprocess = e => {
      if (emitted) return
      const input = e.inputBuffer.getChannelData(0)
      let energy = 0
      for (let i = 0; i < input.length; i++) energy += input[i] * input[i]
      const volume = Math.sqrt(energy / input.length)
      const now = Date.now()

      if (volume > SEUIL) {
        if (!spoke) start = now
        spoke = true
        lastVoice = now
      }
      if (spoke) chunks.push(new Float32Array(input))

      const finished = spoke && (now - lastVoice > SILENCE_MS || now - start > MAX_MS)
      if (finished) {
        const sampleCount = chunks.reduce((s, c) => s + c.length, 0)
        const minSourceSamples = (MIN_SAMPLES / TARGET_RATE) * ctx.sampleRate
        if (sampleCount >= minSourceSamples) {
          emitted = true
          const wav = encodeWav16k(chunks, ctx.sampleRate)
          resetSegment()
          callback.current(wav)
        } else {
          resetSegment()
        }
      }
    }

    source.connect(processor)
    processor.connect(silenceGain)
    silenceGain.connect(ctx.destination)
    void ctx.resume()

    return () => {
      emitted = true
      processor.onaudioprocess = null
      source.disconnect()
      processor.disconnect()
      silenceGain.disconnect()
      void ctx.close()
    }
  }, [stream, paused])

  return { active: stream !== null, error, enable, disable }
}
