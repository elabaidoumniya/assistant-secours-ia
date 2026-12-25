// Mini-scénario simulé pour tester l'interface sans backend (5 étapes seulement).
import type { Answer, ParamedicReport, StepResponse } from './types'

interface MockStep {
  kind: 'action' | 'question' | 'end'
  text: string
  skippable?: boolean
}

const SESSION_ID = 'mock-session'

const STEPS: MockStep[] = [
  {
    kind: 'action',
    text: "Vérifiez que la zone est sûre pour vous et pour la victime (circulation, feu, danger électrique). Dites « ok » quand c'est fait.",
  },
  {
    kind: 'question',
    text: "Secouez doucement ses épaules et demandez fort : « Vous m'entendez ? » La victime répond-elle ou bouge-t-elle ?",
  },
  {
    kind: 'action',
    text: "Appelez le 141 (ou le 15) dès maintenant, ou demandez à quelqu'un de le faire, puis mettez le téléphone en haut-parleur et suivez les consignes. Dites « ok » quand l'appel est lancé.",
  },
  {
    kind: 'action',
    skippable: true,
    text: "Si un défibrillateur (DAE) est disponible, faites-le apporter sans retarder les compressions. Dès qu'il est là, allumez-le et suivez ses instructions vocales. Dites « ok », ou « non » s'il n'y en a pas.",
  },
  {
    kind: 'end',
    text: "Laissez les secours prendre le relais et décrivez-leur ce que vous avez fait. Ce moment peut être éprouvant : n'hésitez pas à en parler à quelqu'un.",
  },
]

let index = 0
let answers: Answer[] = []
let startedAt = new Date().toISOString()

function report(): ParamedicReport {
  const finished = STEPS[index].kind === 'end'
  const dae = answers[3]
  return {
    session_id: SESSION_ID,
    urgence_type: 'arret_cardiaque',
    age_group: 'adulte',
    heure_debut: startedAt,
    statut: finished ? 'termine' : 'en_cours',
    issue: finished ? 'relais_secours' : null,
    motif_escalade: null,
    observations: [
      { label: 'Victime consciente', value: answers[1] ?? null, kind: 'texte' },
      { label: 'Appel confirmé à', value: answers[2] ? new Date().toISOString() : null, kind: 'heure' },
      {
        label: 'Défibrillateur (DAE)',
        value: dae === 'non' ? 'indisponible' : dae ? 'disponible' : null,
        kind: 'texte',
      },
      { label: 'Cycles de compressions confirmés', value: '0', kind: 'texte' },
    ],
  }
}

function response(notice: string | null): StepResponse {
  const step = STEPS[index]
  const finished = step.kind === 'end'
  return {
    session_id: SESSION_ID,
    intent: 'arret_cardiaque',
    step_text: step.text,
    step_kind: step.kind,
    skippable: step.skippable ?? false,
    notice,
    status: finished ? 'termine' : 'en_cours',
    outcome: finished ? 'relais_secours' : null,
    gps_data: null,
    paramedic_report: report(),
  }
}

export async function mockStart(): Promise<StepResponse> {
  index = 0
  answers = []
  startedAt = new Date().toISOString()
  return response(null)
}

export async function mockSendAnswer(answer: Answer): Promise<StepResponse> {
  if (STEPS[index].kind === 'end') return response(null)
  if (answer === 'incertain') {
    return response("Je n'ai pas compris. Répondez par « oui », « non » ou « ok ».")
  }
  answers.push(answer)
  index += 1
  return response(null)
}