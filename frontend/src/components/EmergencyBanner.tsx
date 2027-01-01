import { useLanguage } from "../i18n/LanguageContext";
import { MOROCCO_EMERGENCY_NUMBERS } from "../types/emergency";

export function EmergencyBanner() {
  const { locale, t } = useLanguage();

  return (
    <section className="emergency-banner" aria-label={t.emergencyNumbers}>
      <div className="emergency-banner__numbers">
        {MOROCCO_EMERGENCY_NUMBERS.map(({ number, label }) => (
          <a key={number} href={`tel:${number}`} className="emergency-call"
             aria-label={`${t.call} ${number} (${label[locale]})`}>
            <span className="emergency-call__num" dir="ltr">{number}</span>
            <span className="emergency-call__label">{label[locale]}</span>
          </a>
        ))}
      </div>
    </section>
  );
}