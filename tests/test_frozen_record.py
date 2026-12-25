"""The frozen record of notebook 05 must be reproducible from the committed checkpoints."""
import pytest

torch = pytest.importorskip("torch")
import check_frozen_record as cfr  # noqa: E402


def test_frozen_record_matches_stored_checksum():
    result = cfr.rebuild()
    assert result["match"], result


def test_weight_hash_detects_a_change():
    state = {"w": torch.zeros(3)}
    changed = {"w": torch.tensor([0.0, 0.0, 1e-7])}
    assert cfr.state_sha256(state) != cfr.state_sha256(changed)
