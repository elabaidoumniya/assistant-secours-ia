import { useEffect, useRef, useState } from "react";
import type { Locale } from "../types/emergency";
import { T } from "../i18n/translations";

export function MicButton({ locale, onAudio }: { locale: Locale; onAudio: (audio: Blob) => void }) {
  const [recording, setRecording] = useState(false);
  const [error, setError] = useState(false);
  const recorder = useRef<MediaRecorder | null>(null);
  const pending = useRef(false);

  // coupe le micro si le composant disparaît
  useEffect(() => () => {
    recorder.current?.stream.getTracks().forEach((t) => t.stop());
  }, []);

  const toggle = async () => {
    if (recording) return recorder.current?.stop();
    if (pending.current) return;
    pending.current = true;
    setError(false);
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const rec = new MediaRecorder(stream);
      const chunks: Blob[] = [];
      rec.ondataavailable = (e) => chunks.push(e.data);
      rec.onstop = () => {
        stream.getTracks().forEach((t) => t.stop());
        setRecording(false);
        onAudio(new Blob(chunks, { type: rec.mimeType }));
      };
      recorder.current = rec;
      rec.start();
      setRecording(true);
    } catch {
      setError(true);
    } finally {
      pending.current = false;
    }
  };

  return (
    <div dir={T[locale].dir}>
      <button type="button" aria-pressed={recording} onClick={toggle}>
        {recording ? T[locale].micStop : T[locale].micStart}
      </button>
      {error && <p role="alert">{T[locale].micError}</p>}
    </div>
  );
}