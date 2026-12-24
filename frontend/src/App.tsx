import { useEffect, useState } from 'react'
import { sendAnswer, startSession } from './api/client'
import type { Answer, StepResponse } from './api/types'
import BilanPanel from './components/BilanPanel'
import ConsigneCard from './components/ConsigneCard'
import './App.css'

const ERROR_MESSAGE = 'Impossible de joindre le service. Appelez le 141 ou le 15.'

export default function App() {
  const [step, setStep] = useState<StepResponse | null>(null)
  const [busy, setBusy] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let cancelled = false
    startSession()
      .then((first) => {
        if (!cancelled) setStep(first)
      })
      .catch(() => {
        if (!cancelled) setError(ERROR_MESSAGE)
      })
      .finally(() => {
        if (!cancelled) setBusy(false)
      })
    return () => {
      cancelled = true
    }
  }, [])

  async function restart() {
    setBusy(true)
    setError(null)
    try {
      setStep(await startSession())
    } catch {
      setError(ERROR_MESSAGE)
    } finally {
      setBusy(false)
    }
  }

  async function answer(value: Answer) {
    if (!step) return
    setBusy(true)
    setError(null)
    try {
      setStep(await sendAnswer(step.session_id, value))
    } catch {
      setError(ERROR_MESSAGE)
    } finally {
      setBusy(false)
    }
  }

  return (
    <main className="app">
      {/* Le bandeau 141 / 15 est un composant de Khadija : à placer ici. */}
      <h1 className="app__title">Assistant de secours IA</h1>

      {error && (
        <p className="app__error" role="alert">
          {error}
        </p>
      )}

      {step ? (
        <>
          <ConsigneCard step={step} busy={busy} onAnswer={answer} onRestart={restart} />
          <BilanPanel report={step.paramedic_report} />
        </>
      ) : (
        !error && <p>Chargement…</p>
      )}

      {!step && error && (
        <button type="button" onClick={restart} disabled={busy}>
          Réessayer
        </button>
      )}
    </main>
  )
}