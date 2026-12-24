import pytest

from backend.app.graph.edges import FLOWS, START_STEP, validate_flow


@pytest.mark.parametrize("urgence", sorted(FLOWS))
def test_chaque_parcours_est_valide(urgence):
    validate_flow(FLOWS[urgence])
    assert START_STEP in FLOWS[urgence]