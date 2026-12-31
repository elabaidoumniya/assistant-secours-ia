import type { ParamedicReport } from '../api/types'

const INCONNU = 'inconnu'

const ISSUES: Record<string, string> = {
  victime_consciente: 'Victime consciente',
  respire_normalement: 'Respire normalement',
  relais_secours: 'Relais confié aux secours',
  desobstruction: 'Voies respiratoires dégagées',
  perte_de_connaissance: 'Perte de connaissance : réanimation à commencer',
  escalade: 'Redirigé vers le 141 ou le 15',
}

function heure(iso: string | null): string {
  if (!iso) return INCONNU
  const date = new Date(iso)
  return Number.isNaN(date.getTime()) ? INCONNU : date.toLocaleTimeString('fr-FR')
}

export default function BilanPanel({ report }: { report: ParamedicReport | null }) {
  if (!report) return null

  const rows: [string, string][] = [
    ['Début de la session', heure(report.heure_debut)],
    ...report.observations.map((o): [string, string] => [
      o.label,
      o.kind === 'heure' ? heure(o.value) : (o.value ?? INCONNU),
    ]),
    ['Issue', report.issue ? (ISSUES[report.issue] ?? report.issue) : 'en cours'],
  ]
  if (report.motif_escalade) rows.push(["Motif d'escalade", report.motif_escalade])

  return (
    <details className="bilan" open={report.statut !== 'en_cours'}>
      <summary className="bilan__title">Bilan secouriste</summary>
      <dl className="bilan__list">
        {rows.map(([label, value], i) => (
          <div className="bilan__row" key={`${label}-${i}`}>
            <dt>{label}</dt>
            <dd className={value === INCONNU ? 'bilan__unknown' : undefined}>{value}</dd>
          </div>
        ))}
      </dl>
    </details>
  )
}