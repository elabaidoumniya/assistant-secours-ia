export type Locale = "fr" | "ar" | "darija";

export interface EmergencyNumber {
  number: "141" | "15" | "19" | "177";
  label: Record<Locale, string>;
}

export const MOROCCO_EMERGENCY_NUMBERS: readonly EmergencyNumber[] = [
  { number: "141", label: { fr: "SAMU", ar: "الإسعاف الطبي", darija: "الإسعاف" } },
  { number: "15", label: { fr: "Protection civile", ar: "الوقاية المدنية", darija: "الوقاية المدنية" } },
  { number: "19", label: { fr: "Police", ar: "الشرطة", darija: "البوليس" } },
  { number: "177", label: { fr: "Gendarmerie", ar: "الدرك الملكي", darija: "الجدارمية" } },
];