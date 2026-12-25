import type { UrgenceType } from '../api/types'

interface Props {
  busy: boolean
  onChoose: (urgence: UrgenceType) => void
}

const CHOIX: { type: UrgenceType; label: string; aide: string }[] = [
  {
    type: 'arret_cardiaque',
    label: 'Arrêt cardiaque',
    aide: 'La victime est inconsciente et ne respire pas, ou respire anormalement.',
  },
  {
    type: 'etouffement',
    label: 'Étouffement',
    aide: "La victime s'étouffe avec un aliment ou un objet.",
  },
]

export default function ChoixUrgence({ busy, onChoose }: Props) {
  return (
    <section className="choix" aria-label="Choix de l'urgence">
      <p className="choix__question">Que se passe-t-il ?</p>
      {CHOIX.map((choix) => (
        <button
          key={choix.type}
          type="button"
          className="choix__button"
          disabled={busy}
          onClick={() => onChoose(choix.type)}
        >
          <span className="choix__label">{choix.label}</span>
          <span className="choix__aide">{choix.aide}</span>
        </button>
      ))}
    </section>
  )
}