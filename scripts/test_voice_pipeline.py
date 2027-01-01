"""Vérification réelle de bout en bout du pipeline vocal local (J4).

Usages :
    # Test complet TTS -> Silero VAD -> Faster-Whisper (sans vidéo bruitée !)
    python -m scripts.test_voice_pipeline --roundtrip

    # Test sur un fichier audio précis
    python -m scripts.test_voice_pipeline chemin/vers/audio.wav --language fr
"""
from __future__ import annotations

import argparse
import os
import time
from pathlib import Path

from backend.app.services.speech_service import SpeechService, TTSUnavailableError

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MODELS_DIR = ROOT / "models"


def build_local_service(whisper_model: str = "small") -> SpeechService:
    whisper_dir = os.getenv("WHISPER_MODEL_DIR")
    if not whisper_dir and (DEFAULT_MODELS_DIR / "whisper").is_dir():
        whisper_dir = str(DEFAULT_MODELS_DIR / "whisper")

    piper_fr = os.getenv("PIPER_MODEL_FR", str(DEFAULT_MODELS_DIR / "piper" / "fr_FR-siwis-medium.onnx"))
    piper_ar = os.getenv("PIPER_MODEL_AR", str(DEFAULT_MODELS_DIR / "piper" / "ar_JO-kareem-medium.onnx"))

    return SpeechService(
        whisper_model_name=whisper_model,
        whisper_model_dir=whisper_dir,
        piper_models={"fr": piper_fr, "ar": piper_ar},
    )


def run_roundtrip(service: SpeechService, text: str, language: str) -> None:
    print(f"\n[1/2] Synthèse vocale (Piper TTS, {language}) : {text!r}")
    t0 = time.perf_counter()
    wav_bytes = service.synthesize(text, language=language)
    t_tts = time.perf_counter() - t0
    out_path = ROOT / "scripts" / f"out_test_{language}.wav"
    out_path.write_bytes(wav_bytes)
    print(f"      OK ({len(wav_bytes)} octets en {t_tts:.2f}s) -> {out_path}")

    print("\n[2/2] Transcription (Faster-Whisper + Silero VAD) sur le WAV généré...")
    t0 = time.perf_counter()
    res = service.transcribe(wav_bytes, filename=out_path.name, language=language)
    t_stt = time.perf_counter() - t0
    print(f"      Texte transcrit : {res.text!r}")
    print(f"      Langue={res.language} | Durée={res.duration}s | Confiance={res.confidence} | "
          f"NoSpeech={res.no_speech} | Réponse={res.parsed_answer} | Latence={t_stt:.2f}s")


def main() -> None:
    parser = argparse.ArgumentParser(description="Test réel STT/VAD/TTS.")
    parser.add_argument("audio", nargs="?", help="Chemin vers un fichier audio à transcrire.")
    parser.add_argument("--language", default="fr", choices=["fr", "ar", "darija", "auto"])
    parser.add_argument("--whisper-model", default=os.getenv("WHISPER_MODEL", "small"))
    parser.add_argument("--roundtrip", action="store_true", help="Génère un WAV avec Piper puis le transcrit.")
    parser.add_argument(
        "--text",
        default="Vérifiez que la zone est sûre. Est-ce que la victime répond ?",
        help="Texte pour le test --roundtrip.",
    )
    args = parser.parse_args()

    service = build_local_service(whisper_model=args.whisper_model)
    print("Statut initial :", service.status())

    if args.roundtrip:
        try:
            run_roundtrip(service, args.text, "fr" if args.language == "auto" else args.language)
        except TTSUnavailableError as exc:
            print(f"\n[ATTENTION] TTS indisponible : {exc}")
            print("Lancez d'abord : python -m scripts.download_voice_models")
            raise SystemExit(1)

    if args.audio:
        path = Path(args.audio)
        audio_bytes = path.read_bytes()
        lang = None if args.language == "auto" else args.language
        t0 = time.perf_counter()
        res = service.transcribe(audio_bytes, filename=path.name, language=lang)
        elapsed = time.perf_counter() - t0
        print(f"\nFichier : {path}")
        print(f"Texte   : {res.text!r}")
        print(f"Langue={res.language} | Durée={res.duration}s | Confiance={res.confidence} | "
              f"NoSpeech={res.no_speech} | Réponse={res.parsed_answer} | Latence={elapsed:.2f}s")


if __name__ == "__main__":
    main()
