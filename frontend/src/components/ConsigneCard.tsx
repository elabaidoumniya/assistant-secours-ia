import type { Answer, StepResponse } from '../api/types'

interface Props {
  step: StepResponse
  busy: boolean
  onAnswer: (answer: Answer) => void
  onRestart: () => void
}

export default function ConsigneCard({ step, busy, onAnswer, onRestart }: Props) {
  const isEnd = step.step_kind === 'end'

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
            Nouvelle session
          </button>
        </div>
      ) : (
        <div className="consigne__actions">
          {step.step_kind === 'question' ? (
            <>
              <button type="button" disabled={busy} onClick={() => onAnswer('oui')}>
                Oui
              </button>
              <button type="button" disabled={busy} onClick={() => onAnswer('non')}>
                Non
              </button>
            </>
          ) : (
            <>
              <button type="button" disabled={busy} onClick={() => onAnswer('ok')}>
                OK, c'est fait
              </button>
              {step.skippable && (
                <button
                  type="button"
                  className="secondary"
                  disabled={busy}
                  onClick={() => onAnswer('non')}
                >
                  Non, impossible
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
            Je ne sais pas
          </button>
        </div>
      )}
    </section>
  )
}