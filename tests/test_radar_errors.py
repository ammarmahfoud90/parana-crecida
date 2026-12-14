import pytest

from scripts.radar_errors import cases, verify


def test_area_conservation_for_both_masks():
    assert len(cases()) == 8
    for row in cases():
        cell = [0, row["area_km2"], *(row[m][k] for m in ("current", "blend")
                                     for k in ("fp_km2", "fn_km2"))]
        verify(row, [cell])
        cell[-1] += 1
        with pytest.raises(ValueError):
            verify(row, [cell])
