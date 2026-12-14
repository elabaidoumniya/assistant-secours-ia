"""Découpage d'un protocole de secours en étapes atomiques (une étape = un chunk)."""
from __future__ import annotations

import json
import re
import uuid
from dataclasses import dataclass, asdict
from pathlib import Path

MAX_STEP_CHARS = 320  # une consigne doit rester courte
STEP_RE = re.compile(r"^\s*(\d{1,3})[.)]\s+(.*\S)\s*$")
_NAMESPACE = uuid.UUID("6f1c7a3e-5b1e-4d0e-9d0b-0a5a5e5c0de1")


class ChunkError(ValueError):
    """Protocole mal formé : on refuse d'indexer plutôt que d'indexer du contenu douteux."""


@dataclass(frozen=True)
class Chunk:
    id: str
    text: str
    urgence_type: str
    age_group: str
    step_order: int
    source: str

    def payload(self) -> dict:
        return asdict(self)


def parse_front_matter(text: str) -> tuple[dict, str]:
    """Lit un en-tête '--- clé: valeur ---'. Retourne (métadonnées, corps)."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, text
    meta: dict[str, str] = {}
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            return meta, "\n".join(lines[i + 1:])
        if ":" in lines[i]:
            key, _, value = lines[i].partition(":")
            meta[key.strip()] = value.strip().strip('"').strip("'")
    raise ChunkError("En-tête '---' non refermé.")


def split_into_steps(body: str) -> list[tuple[int, str]]:
    """Découpe le corps en (numéro, texte). Les lignes de continuation sont rattachées."""
    steps: list[list] = []
    for line in body.splitlines():
        if not line.strip():
            continue
        match = STEP_RE.match(line)
        if match:
            steps.append([int(match.group(1)), match.group(2)])
        elif steps:
            steps[-1][1] += " " + line.strip()
    orders = [o for o, _ in steps]
    if len(orders) != len(set(orders)):
        raise ChunkError(f"Numéros d'étapes en double : {orders}")
    return [(o, re.sub(r"\s+", " ", t).strip()) for o, t in sorted(steps)]


def make_chunk_id(urgence_type: str, age_group: str, step_order: int) -> str:
    """Identifiant stable : relancer l'ingestion met à jour au lieu de dupliquer."""
    return str(uuid.uuid5(_NAMESPACE, f"{urgence_type}:{age_group}:{step_order}"))


def chunk_protocol_text(text: str, *, urgence_type: str | None = None,
                        age_group: str | None = None, source: str | None = None) -> list[Chunk]:
    meta, body = parse_front_matter(text)
    urgence_type = meta.get("urgence_type", urgence_type)
    age_group = meta.get("age_group", age_group)
    source = meta.get("source", source) or "inconnue"
    if not urgence_type or not age_group:
        raise ChunkError("urgence_type et age_group sont obligatoires (en-tête ou arguments).")
    steps = split_into_steps(body)
    if not steps:
        raise ChunkError("Aucune étape numérotée trouvée.")
    chunks = []
    for order, step_text in steps:
        if len(step_text) > MAX_STEP_CHARS:
            raise ChunkError(f"Étape {order} trop longue ({len(step_text)} car.) : découpez-la.")
        chunks.append(Chunk(make_chunk_id(urgence_type, age_group, order), step_text,
                            urgence_type, age_group, order, source))
    return chunks


def read_pdf_text(path: Path) -> str:
    from pypdf import PdfReader  # import tardif : utile seulement pour les PDF
    return "\n".join((page.extract_text() or "") for page in PdfReader(str(path)).pages)


def chunk_file(path: str | Path) -> list[Chunk]:
    path = Path(path)
    if path.suffix.lower() == ".pdf":
        sidecar = path.with_suffix(".meta.json")
        if not sidecar.exists():
            raise ChunkError(f"{path.name} : fichier {sidecar.name} requis (urgence_type, age_group, source).")
        meta = json.loads(sidecar.read_text(encoding="utf-8"))
        return chunk_protocol_text(read_pdf_text(path), source=meta.get("source", path.name),
                                   urgence_type=meta.get("urgence_type"), age_group=meta.get("age_group"))
    return chunk_protocol_text(path.read_text(encoding="utf-8"), source=path.name)


def chunk_directory(directory: str | Path) -> list[Chunk]:
    chunks: list[Chunk] = []
    for path in sorted(Path(directory).iterdir()):
        if path.suffix.lower() in {".md", ".txt", ".pdf"}:
            chunks.extend(chunk_file(path))
    return chunks


if __name__ == "__main__":  # python -m knowledge_base.ingestion.chunker data/protocoles
    import sys
    for c in chunk_directory(sys.argv[1] if len(sys.argv) > 1 else "data/protocoles"):
        print(f"[{c.urgence_type}/{c.age_group}] étape {c.step_order:>2} : {c.text}")