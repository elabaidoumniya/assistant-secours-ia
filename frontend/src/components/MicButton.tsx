import { useLanguage } from '../i18n/LanguageContext'

interface Props {
  active: boolean
  sending: boolean
  error: boolean
  message: 'notUnderstood' | 'voiceError' | null
  onToggle: () => void
}

export function MicButton({ active, sending, error, message, onToggle }: Props) {
  const { t } = useLanguage()
  return (
    <div className="mic">
      <button type="button" className="button-secondary mic__button" aria-pressed={active} onClick={onToggle}>
        {active ? t.micStop : t.micStart}
      </button>
      {active && <p role="status">{sending ? t.micSending : t.micListening}</p>}
      {error && <p role="alert">{t.micError}</p>}
      {message && <p role="alert">{t[message]}</p>}
    </div>
  )
}