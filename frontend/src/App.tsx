import { useState } from 'react'
import { sendAnswer, startSession } from './api/client'
import type { Answer, StepResponse, UrgenceType } from './api/types'
import BilanPanel from './components/BilanPanel'
import ChoixUrgence from './components/ChoixUrgence'
import ConsigneCard from './components/ConsigneCard'
import { EmergencyBanner } from './components/EmergencyBanner'
import type { Locale } from './types/emergency'
import './App.css'

const ERROR_MESSAGE = 'Impossible de joindre le service. Appelez le 141 ou le 15.'

const LOCALES: Locale[] = ['fr', 'ar', 'darija']

export default function App() {
  const [step, setStep] = useState<StepResponse | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const [locale, setLocale] = useState<Locale>('fr')
  const [speakerReady, setSpeakerReady] = useState(false)

  async function begin(urgence: UrgenceType) {
    setBusy(true)
    setError(null)
    try {
      setStep(await startSession(urgence))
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

  function backToHome() {
    setStep(null)
    setError(null)
  }

  return (
    <>
      <EmergencyBanner locale={locale} onSpeakerAck={setSpeakerReady} />

      <main className="app app-main" dir={locale === 'ar' ? 'rtl' : 'ltr'}>
        <div className="app__topbar">
          <div className="locale-switch" role="group" aria-label="Langue">
            {LOCALES.map((lang) => (
              <button
                key={lang}
                type="button"
                aria-pressed={locale === lang}
                onClick={() => setLocale(lang)}
              >
                {lang.toUpperCase()}
              </button>
            ))}
          </div>

          <span className="speaker-status">
            Haut-parleur : {speakerReady ? 'actif' : 'non confirmé'}
          </span>
        </div>

        <h1 className="app__title">Assistant de secours IA</h1>

        {error && (
          <p className="app__error" role="alert">
            {error}
          </p>
        )}

        {step ? (
          <>
            <ConsigneCard
              step={step}
              busy={busy}
              onAnswer={answer}
              onRestart={backToHome}
            />
            <BilanPanel report={step.paramedic_report} />
          </>
        ) : (
          <ChoixUrgence busy={busy} onChoose={begin} />
        )}
      </main>
    </>
  )
}