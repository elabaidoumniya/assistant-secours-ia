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
    <section className={`consigne consigne--${step.status}`} aria-live="polite">
      {step.notice && (
        <p className="consigne__notice" role="alert">
          {step.notice}
        </p>
      )}

      <p className="consigne__text">{step.step_text}</p>

      {isEnd ? (
        <div className="consigne__actions">
          <button type="button" disabled={busy} onClick={onRestart}>
            {t.newSession}
          </button>
        </div>
      ) : (
        <div className="consigne__actions">
          {step.step_kind === 'question' ? (
            <>
              <button type="button" disabled={busy} onClick={() => onAnswer('oui')}>
                {t.yes}
              </button>
              <button type="button" disabled={busy} onClick={() => onAnswer('non')}>
                {t.no}
              </button>
            </>
          ) : (
            <>
              <button type="button" disabled={busy} onClick={() => onAnswer('ok')}>
                {t.done}
              </button>
              {step.skippable && (
                <button
                  type="button"
                  className="secondary"
                  disabled={busy}
                  onClick={() => onAnswer('non')}
                >
                  {t.impossible}
                </button>
              )}
            </>
          )}
          <button
            type="button"
            className="link"
            disabled={busy}
            onClick={() => onAnswer('incertain')}
          >
            {t.dontKnow}
          </button>
        </div>
      )}
    </section>
  )
}