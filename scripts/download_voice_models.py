"""Télécharge localement les modèles vocaux (J4) AVANT le lancement Docker hors ligne.

Usage :
    python -m scripts.download_voice_models
    python -m scripts.download_voice_models --whisper-model small --skip-ar

Les fichiers sont placés dans ./models/ (ignoré par Git) puis montés en lecture seule
dans le conteneur backend sur le réseau isolé (internal: true).
"""
from __future__ import annotations

import argparse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WHISPER_DIR = ROOT / "models" / "whisper"
PIPER_DIR = ROOT / "models" / "piper"

PIPER_VOICE_URLS = {
    "fr": {
        "onnx": "https://huggingface.co/rhasspy/piper-voices/resolve/main/fr/fr_FR/siwis/medium/fr_FR-siwis-medium.onnx",
        "json": "https://huggingface.co/rhasspy/piper-voices/resolve/main/fr/fr_FR/siwis/medium/fr_FR-siwis-medium.onnx.json",
        "name": "fr_FR-siwis-medium",
    },
    "ar": {
        "onnx": "https://huggingface.co/rhasspy/piper-voices/resolve/main/ar/ar_JO/kareem/medium/ar_JO-kareem-medium.onnx",
        "json": "https://huggingface.co/rhasspy/piper-voices/resolve/main/ar/ar_JO/kareem/medium/ar_JO-kareem-medium.onnx.json",
        "name": "ar_JO-kareem-medium",
    },
}


def download_file(url: str, dest: Path) -> None:
    if dest.is_file() and dest.stat().st_size > 0:
        print(f"[skip] {dest.name} déjà présent ({dest.stat().st_size // 1024} Ko)")
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    print(f"[download] {dest.name} ...")
    urllib.request.urlretrieve(url, tmp)
    tmp.replace(dest)
    print(f"[ok] {dest} ({dest.stat().st_size // 1024} Ko)")


def download_whisper(model_name: str) -> None:
    from faster_whisper.utils import download_model

    WHISPER_DIR.mkdir(parents=True, exist_ok=True)
    print(f"[download] Faster-Whisper '{model_name}' -> {WHISPER_DIR} ...")
    path = download_model(model_name, cache_dir=str(WHISPER_DIR))
    print(f"[ok] Whisper prêt : {path}")


def download_piper(langs: list[str]) -> None:
    for lang in langs:
        info = PIPER_VOICE_URLS[lang]
        download_file(info["onnx"], PIPER_DIR / f"{info['name']}.onnx")
        download_file(info["json"], PIPER_DIR / f"{info['name']}.onnx.json")


def main() -> None:
    parser = argparse.ArgumentParser(description="Télécharge les modèles Whisper et Piper en local.")
    parser.add_argument("--whisper-model", default="small", help="Taille Whisper (tiny, base, small, medium)")
    parser.add_argument("--skip-whisper", action="store_true")
    parser.add_argument("--skip-ar", action="store_true", help="Ne télécharge que la voix française Piper")
    parser.add_argument("--skip-piper", action="store_true")
    args = parser.parse_args()

    if not args.skip_whisper:
        download_whisper(args.whisper_model)
    if not args.skip_piper:
        langs = ["fr"] if args.skip_ar else ["fr", "ar"]
        download_piper(langs)
    print("\nModèles locaux prêts dans ./models/")


if __name__ == "__main__":
    main()
