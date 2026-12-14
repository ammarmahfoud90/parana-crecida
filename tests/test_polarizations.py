import pytest

from scripts.compare_polarizations import cases, cutoff


def test_frozen_pairs():
    rows = cases()
    assert len({(r["key"], r["end"]) for r in rows}) == len(rows) == 22
    assert all(r["outside"]["iou"] is not None for r in rows)


def test_adaptation_bounds_and_missing_reference():
    assert cutoff(-31) == -27
    assert cutoff(-25.5) == -24.5
    assert cutoff(-20) == -23
    with pytest.raises(ValueError):
        cutoff(None)
