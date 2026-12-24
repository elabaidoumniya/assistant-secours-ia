import type { ParamedicReport } from '../api/types'

const INCONNU = 'inconnu'
const ISSUES: Record<string, string> = {
  victime_consciente: 'Victime consciente',
  respire_normalement: 'Respire normalement',
  relais_secours: 'Relais confié aux secours',
  escalade: 'Redirigé vers le 141 ou le 15',
}

function heure(iso: string | null): string {
  if (!iso) return INCONNU
  const date = new Date(iso)
  return Number.isNaN(date.getTime()) ? INCONNU : date.toLocaleTimeString('fr-FR')
}

function texte(value: string | null): string {
  return value ?? INCONNU
}

export default function BilanPanel({ report }: { report: ParamedicReport | null }) {
  if (!report) return null

  const rows: [string, string][] = [
    ['Début de la session', heure(report.heure_debut)],
    ['Victime consciente', texte(report.conscient)],
    ['Respiration normale', texte(report.respiration_normale)],
    ['Appel confirmé à', heure(report.appel_confirme_a)],
    ['Défibrillateur (DAE)', texte(report.dae)],
    ['Compressions demandées à', heure(report.compressions_demandees_a)],
    ['Cycles de compressions confirmés', String(report.cycles_compressions_confirmes)],
    ['Respiration reprise', texte(report.respiration_reprise)],
    ['Secours arrivés', texte(report.secours_arrives)],
    ['Issue', report.issue ? (ISSUES[report.issue] ?? report.issue) : 'en cours'],
  ]
  if (report.motif_escalade) rows.push(["Motif d'escalade", report.motif_escalade])

  return (
    <aside className="bilan" aria-label="Bilan secouriste">
      <h2 className="bilan__title">Bilan secouriste</h2>
      <dl className="bilan__list">
        {rows.map(([label, value]) => (
          <div className="bilan__row" key={label}>
            <dt>{label}</dt>
            <dd className={value === INCONNU ? 'bilan__unknown' : undefined}>{value}</dd>
          </div>
        ))}
      </dl>
    </aside>
  )
}