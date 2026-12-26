import { useState } from 'react'
import { sendAnswer, startSession } from './api/client'
import type { Answer, StepResponse, UrgenceType } from './api/types'
import BilanPanel from './components/BilanPanel'
import ChoixUrgence from './components/ChoixUrgence'
import ConsigneCard from './components/ConsigneCard'
import { EmergencyBanner } from './components/EmergencyBanner'
import { useLanguage } from './i18n/LanguageContext'
import type { Locale } from './types/emergency'
import './App.css'

const LANGUAGES: { code: Locale; label: string }[] = [
  { code: 'fr', label: 'Français' },
  { code: 'ar', label: 'العربية' },
  { code: 'darija', label: 'الدارجة' },
]

export default function App() {
  const { locale, setLocale, t } = useLanguage()
  const [step, setStep] = useState<StepResponse | null>(null)
  const [busy, setBusy] = useState(false)
  const [hasError, setHasError] = useState(false)

  async function run(request: () => Promise<StepResponse>) {
    setBusy(true)
    setHasError(false)
    try {
      setStep(await request())
    } catch {
      setHasError(true)
    } finally {
      setBusy(false)
    }
  }

  const begin = (urgence: UrgenceType) => run(() => startSession(urgence))

  const answer = (value: Answer) => {
    if (step) run(() => sendAnswer(step.session_id, value))
  }

  function backToHome() {
    setStep(null)
    setHasError(false)
  }

  return (
    <>
      <EmergencyBanner />

      <main className="app app-main">
        <div className="app__topbar">
          <div className="locale-switch" role="group" aria-label={t.language}>
            {LANGUAGES.map(({ code, label }) => (
              <button
                key={code}
                type="button"
                aria-pressed={locale === code}
                disabled={busy || step !== null}
                onClick={() => setLocale(code)}
              >
                {label}
              </button>
            ))}
          </div>
        </div>

        <h1 className="app__title">{t.title}</h1>

        {hasError && (
          <p className="app__error" role="alert">{t.serviceError}</p>
        )}

        {step ? (
          <>
            <ConsigneCard step={step} busy={busy} onAnswer={answer} onRestart={backToHome} />
            <BilanPanel report={step.paramedic_report} />
          </>
        ) : (
          <ChoixUrgence busy={busy} onChoose={begin} />
        )}
      </main>
    </>
  )
}