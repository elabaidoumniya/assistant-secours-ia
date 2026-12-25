// Miroir de backend/app/schemas.py : à garder synchronisé avec le contrat d'API.

export type UrgenceType = 'arret_cardiaque' | 'etouffement'
export type Answer = 'oui' | 'non' | 'ok' | 'incertain'
export type StepKind = 'action' | 'question' | 'end'
export type Status = 'en_cours' | 'termine' | 'escalade'

export interface GPSData {
  latitude: number
  longitude: number
  accuracy?: number | null
}

export interface Observation {
  label: string
  value: string | null
  kind: 'texte' | 'heure'
}

export interface ParamedicReport {
  session_id: string
  urgence_type: string
  age_group: string
  heure_debut: string | null
  statut: Status
  issue: string | null
  motif_escalade: string | null
  observations: Observation[]
}

export interface StepResponse {
  session_id: string
  intent: string
  step_text: string
  step_kind: StepKind
  skippable: boolean
  notice: string | null
  status: Status
  outcome: string | null
  gps_data: GPSData | null
  paramedic_report: ParamedicReport | null
}