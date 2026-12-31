import type { Answer, StepResponse } from '../api/types'
import { useLanguage } from '../i18n/LanguageContext'

interface Props {
  step: StepResponse
  busy: boolean
  onAnswer: (answer: Answer) => void
  onRestart: () => void
}

export default function ConsigneCard({ step, busy, onAnswer, onRestart }: Props) {
  const isEnd = step.step_kind === 'end'
  const { t } = useLanguage()
    return (
    <section
      className={`consigne consigne--${step.status}`}
      aria-live="polite"
      aria-busy={busy}
    >
      {step.status === 'escalade' && (
        <div className="appels">
          <a className="appel" href="tel:141">{t.call141}</a>
          <a className="appel" href="tel:15">{t.call15}</a>
        </div>
      )}

      {step.notice && <p className="consigne__notice" dir="auto">{step.notice}</p>}

      {/* key : rejoue l'animation à chaque nouvelle consigne */}
      <p key={step.step_text} className="consigne__text" dir="auto">{step.step_text}</p>

      <div className="consigne__actions">
        {isEnd ? (
          <button type="button" disabled={busy} onClick={onRestart}>
            {t.newSession}
          </button>
        ) : (
          <>
            {step.step_kind === 'question' ? (
              <>
                <button type="button" disabled={busy} onClick={() => onAnswer('oui')}>
                  {t.yes}
                </button>
                <button type="button" className="secondary" disabled={busy} onClick={() => onAnswer('non')}>
                  {t.no}
                </button>
              </>
            ) : (
              <>
                <button type="button" disabled={busy} onClick={() => onAnswer('ok')}>
                  {t.done}
                </button>
                {step.skippable && (
                  <button type="button" className="secondary" disabled={busy} onClick={() => onAnswer('non')}>
                    {t.impossible}
                  </button>
                )}
              </>
            )}
            <button type="button" className="link" disabled={busy} onClick={() => onAnswer('incertain')}>
              {t.dontKnow}
            </button>
          </>
        )}
      </div>
    </section>
  )
}
  