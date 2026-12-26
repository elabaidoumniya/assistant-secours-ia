import type { ParamedicReport } from '../api/types'
import { useLanguage } from '../i18n/LanguageContext'

const INCONNU = 'inconnu'



function heure(iso: string | null): string {
  if (!iso) return INCONNU
  const date = new Date(iso)
  return Number.isNaN(date.getTime()) ? INCONNU : date.toLocaleTimeString('fr-FR')
}

export default function BilanPanel({ report }: { report: ParamedicReport | null }) {
  const { t } = useLanguage()
  if (!report) return null

    const rows: [string, string][] = [
    [t.sessionStart, heure(report.heure_debut)],
    ...report.observations.map((o): [string, string] => [
      o.label,
      o.kind === 'heure' ? heure(o.value) : (o.value ?? INCONNU),
    ]),
    [t.outcome, report.issue ? (t.issues[report.issue] ?? report.issue) : t.ongoing],
  ]
  if (report.motif_escalade) rows.push([t.escalationReason, report.motif_escalade])


  return (
        <aside className="bilan" aria-label={t.reportTitle}>
      <h2 className="bilan__title">{t.reportTitle}</h2>
      <dl className="bilan__list">
        {rows.map(([label, value]) => (
          <div className="bilan__row" key={label}>
            <dt dir="auto">{label}</dt>
            <dd dir="auto" className={value === INCONNU ? 'bilan__unknown' : undefined}>
              {value === INCONNU ? t.unknown : value}
            </dd>
          </div>
        ))}
      </dl>
    </aside>
  )
}