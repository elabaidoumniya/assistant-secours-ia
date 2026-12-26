import type { UrgenceType } from '../api/types'
import { useLanguage } from '../i18n/LanguageContext'

interface Props {
  busy: boolean
  onChoose: (urgence: UrgenceType) => void
}

const CHOIX = ['arret_cardiaque', 'etouffement'] as const satisfies readonly UrgenceType[]

export default function ChoixUrgence({ busy, onChoose }: Props) {
  const { t } = useLanguage()
    return (
    <section className="choix" aria-label={t.choiceLabel}>
      <p className="choix__question">{t.whatHappens}</p>
      {CHOIX.map((type) => (
        <button
          key={type}
          type="button"
          className="choix__button"
          disabled={busy}
          onClick={() => onChoose(type)}
        >
          <span className="choix__label">{t.urgences[type].label}</span>
          <span className="choix__aide">{t.urgences[type].aide}</span>
        </button>
      ))}
    </section>
  )
}