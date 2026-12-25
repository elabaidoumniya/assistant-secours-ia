import React, { useState } from "react";
import { EmergencyBanner } from "./components/EmergencyBanner";
import type { Locale } from "./types/emergency";

export const App: React.FC = () => {
  const [locale, setLocale] = useState<Locale>("fr");
  const [speakerReady, setSpeakerReady] = useState(false);

  return (
    <>
      <EmergencyBanner locale={locale} onSpeakerAck={setSpeakerReady} />

      <main className="app-main">
        <div style={{ display: "flex", gap: 8, marginBottom: 16 }}>
          {(["fr", "ar", "darija"] as Locale[]).map((lang) => (
            <button
              key={lang}
              type="button"
              onClick={() => setLocale(lang)}
            >
              {lang.toUpperCase()}
            </button>
          ))}
        </div>

        <p>État haut-parleur : {speakerReady ? "actif" : "non confirmé"}</p>
      </main>
    </>
  );
};

export default App;