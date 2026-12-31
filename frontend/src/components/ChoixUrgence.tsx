import type { UrgenceType } from '../api/types'

interface Props {
  busy: boolean
  onChoose: (urgence: UrgenceType) => void
}

const CHOIX: { type: UrgenceType; label: string; aide: string; icone: string }[] = [
  {
    type: 'arret_cardiaque',
    label: 'Arrêt cardiaque',
    aide: 'La victime est inconsciente et ne respire pas, ou respire anormalement.',
    icone: 'M12 21S3 15 3 8.500A4.500 4.500 0 0 1 12 6a4.500 4.500 0 0 1 9 2.500C21 15 12 21 12 21ZM4 12h5l2-3 2 6 2-3h5',
  },
  {
    type: 'etouffement',
    label: 'Étouffement',
    aide: "La victime s'étouffe avec un aliment ou un objet.",
    icone: 'M4 8h10a3 3 0 1 0-3-3M3 12h15a3 3 0 1 1-3 3M5 16h5a2.500 2.500 0 1 1-2.500 2.500',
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
          <svg className="choix__icone" viewBox="0 0 24 24" aria-hidden="true">
            <path d={choix.icone} />
          </svg>
          <span className="choix__label">{choix.label}</span>
          <span className="choix__aide">{choix.aide}</span>
        </button>
      ))}
    </section>
  )
}