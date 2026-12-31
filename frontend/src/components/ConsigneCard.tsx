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
    <section
      className={`consigne consigne--${step.status}`}
      aria-live="polite"
      aria-busy={busy}
    >
      {step.status === 'escalade' && (
        <div className="appels">
          <a className="appel" href="tel:141">Appeler le 141</a>
          <a className="appel" href="tel:15">Appeler le 15</a>
        </div>
      )}

      {step.notice && <p className="consigne__notice">{step.notice}</p>}

      {/* key : rejoue l'animation à chaque nouvelle consigne */}
      <p key={step.step_text} className="consigne__text">{step.step_text}</p>

      <div className="consigne__actions">
        {isEnd ? (
          <button type="button" disabled={busy} onClick={onRestart}>
            Nouvelle session
          </button>
        ) : (
          <>
            {step.step_kind === 'question' ? (
              <>
                <button type="button" disabled={busy} onClick={() => onAnswer('oui')}>
                  Oui
                </button>
                <button type="button" className="secondary" disabled={busy} onClick={() => onAnswer('non')}>
                  Non
                </button>
              </>
            ) : (
              <>
                <button type="button" disabled={busy} onClick={() => onAnswer('ok')}>
                  OK, c'est fait
                </button>
                {step.skippable && (
                  <button type="button" className="secondary" disabled={busy} onClick={() => onAnswer('non')}>
                    Non, impossible
                  </button>
                )}
              </>
            )}
            <button type="button" className="link" disabled={busy} onClick={() => onAnswer('incertain')}>
              Je ne sais pas
            </button>
          </>
        )}
      </div>
    </section>
  )
}