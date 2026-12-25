import pytest

from knowledge_base.ingestion.chunker import (MAX_STEP_CHARS, ChunkError, chunk_directory,
                                              chunk_protocol_text, split_into_steps)


def test_pilot_protocol_is_atomic_and_complete():
    chunks = [c for c in chunk_directory("data/protocoles") if c.urgence_type == "arret_cardiaque"]
    assert [c.step_order for c in chunks] == list(range(1, 14))
    assert all(c.urgence_type == "arret_cardiaque" and c.age_group == "adulte" for c in chunks)
    assert all(len(c.text) <= MAX_STEP_CHARS for c in chunks)


def test_continuation_lines_are_joined():
    assert split_into_steps("1. Première\n   suite\n2) Deuxième") == [(1, "Première suite"), (2, "Deuxième")]


def test_ids_are_stable():
    a = chunk_protocol_text("1. a", urgence_type="x", age_group="adulte")
    b = chunk_protocol_text("1. a", urgence_type="x", age_group="adulte")
    assert a[0].id == b[0].id


@pytest.mark.parametrize("text, kwargs", [
    ("1. a\n1. b", dict(urgence_type="x", age_group="adulte")),   # doublon
    ("pas d'étape", dict(urgence_type="x", age_group="adulte")),  # aucune étape
    ("1. a", dict()),                                              # métadonnées manquantes
    ("1. " + "x" * (MAX_STEP_CHARS + 1), dict(urgence_type="x", age_group="adulte")),  # trop long
])
def test_invalid_protocols_are_refused(text, kwargs):
    with pytest.raises(ChunkError):
        chunk_protocol_text(text, **kwargs)