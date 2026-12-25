export type Locale = "fr" | "ar" | "darija";

export interface EmergencyNumber {
  number: "141" | "15" | "112";
  label: string;
  role: string;
}

export const MOROCCO_EMERGENCY_NUMBERS: EmergencyNumber[] = [
  { number: "141", label: "SAMU", role: "Urgence médicale" },
  { number: "15", label: "Protection civile", role: "Secours & incendie" },
  { number: "112", label: "Urgences", role: "Numéro européen / général" },
];