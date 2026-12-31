import { useEffect, useRef, useState } from 'react'

const SEUIL = 0.03, SILENCE_MS = 1200, MAX_MS = 8000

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
    const analyser = ctx.createAnalyser()
    ctx.createMediaStreamSource(stream).connect(analyser)
    void ctx.resume()
    const data = new Float32Array(analyser.fftSize)
    let rec: MediaRecorder
    let start = 0, lastVoice = 0, spoke = false, cancelled = false

    function listen() {
      const chunks: Blob[] = []
      const current = new MediaRecorder(stream!)
      spoke = false
      start = lastVoice = Date.now()
      current.ondataavailable = e => chunks.push(e.data)
      current.onstop = () => {
        if (cancelled) return
        if (spoke) callback.current(new Blob(chunks, { type: current.mimeType }))
        listen()
      }
      rec = current
      current.start()
    }
    listen()

    const timer = setInterval(() => {
      analyser.getFloatTimeDomainData(data)
      const volume = Math.sqrt(data.reduce((s, v) => s + v * v, 0) / data.length)
      const now = Date.now()
      if (volume > SEUIL) { spoke = true; lastVoice = now }
      const finished = spoke && now - lastVoice > SILENCE_MS
      if (rec.state === 'recording' && (finished || now - start > MAX_MS)) rec.stop()
    }, 100)

    return () => {
      cancelled = true
      clearInterval(timer)
      if (rec.state === 'recording') rec.stop()
      void ctx.close()
    }
  }, [stream, paused])

  return { active: stream !== null, error, enable, disable }
}