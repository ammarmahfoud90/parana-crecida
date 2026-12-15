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


def test_cover_accounts_for_unclassified_pixels():
    from scripts.radar_errors import check_cover

    row = {"area_km2": 10, "current": {"fp_km2": 2, "fn_km2": 3, "tp_km2": 4}}
    groups = [[4, 1, 2, 1, 3], [9, 0, 0, 2, 1]]
    check_cover(row, groups)
    with pytest.raises(ValueError):
        check_cover(row, groups[:1])
