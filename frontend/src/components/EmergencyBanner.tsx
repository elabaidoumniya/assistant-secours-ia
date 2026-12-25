import React, { useState } from "react";
import { MOROCCO_EMERGENCY_NUMBERS, type Locale } from "../types/emergency";

interface EmergencyBannerProps {
  locale?: Locale;
  onSpeakerAck?: (acknowledged: boolean) => void;
}

const SPEAKER_COPY: Record<
  Locale,
  {
    bannerTitle: string;
    ackBtn: string;
    ackDone: string;
    dir: "ltr" | "rtl";
  }
> = {
  fr: {
    bannerTitle: "Activez le haut-parleur pour garder les mains libres.",
    ackBtn: "Haut-parleur activé",
    ackDone: "Mains libres OK",
    dir: "ltr",
  },
  ar: {
    bannerTitle: "فعّل مكبر الصوت لإبقاء يديك حرتين.",
    ackBtn: "تم تفعيل مكبر الصوت",
    ackDone: "مكبر الصوت مفعّل",
    dir: "rtl",
  },
  darija: {
    bannerTitle: "Ch3el le haut-parleur bach ybqaw yddik libre.",
    ackBtn: "Haut-parleur mcha3el",
    ackDone: "Mains libres OK",
    dir: "ltr",
  },
};

export const EmergencyBanner: React.FC<EmergencyBannerProps> = ({
  locale = "fr",
  onSpeakerAck,
}) => {
  const [speakerEnabled, setSpeakerEnabled] = useState(false);
  const copy = SPEAKER_COPY[locale];

  const handleToggleSpeaker = () => {
    const next = !speakerEnabled;
    setSpeakerEnabled(next);
    onSpeakerAck?.(next);
  };

  return (
    <header
      className="emergency-banner"
      role="region"
      aria-label="Numéros d'urgence et rappel haut-parleur"
      dir={copy.dir}
    >
      <div className="emergency-banner__numbers">
        {MOROCCO_EMERGENCY_NUMBERS.map((item) => (
          <a
            key={item.number}
            href={`tel:${item.number}`}
            className={`emergency-call emergency-call--${item.number}`}
            aria-label={`Appeler le ${item.number} (${item.label})`}
          >
            <span className="emergency-call__num">{item.number}</span>
            <span className="emergency-call__label">{item.label}</span>
          </a>
        ))}
      </div>

      <div className="emergency-banner__speaker">
        <p className="emergency-banner__speaker-text">{copy.bannerTitle}</p>
        <button
          type="button"
          className={`speaker-btn ${speakerEnabled ? "speaker-btn--active" : ""}`}
          aria-pressed={speakerEnabled}
          onClick={handleToggleSpeaker}
        >
          {speakerEnabled ? copy.ackDone : copy.ackBtn}
        </button>
      </div>
    </header>
  );
};