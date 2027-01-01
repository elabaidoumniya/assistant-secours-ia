import sys
from faster_whisper import WhisperModel

model = WhisperModel("small", device="cpu", compute_type="int8")

for langue in (None, "ar"):   # détection automatique, puis arabe forcé
    segments, info = model.transcribe(sys.argv[1], language=langue, vad_filter=True)
    texte = " ".join(s.text.strip() for s in segments)
    print(f"[{langue or 'auto'}] langue={info.language} : {texte}")