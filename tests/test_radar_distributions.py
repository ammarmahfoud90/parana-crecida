import pytest

from scripts.radar_distributions import decode, verify


def test_negative_half_db_bins_and_distinct_labels():
    for c in (1, 3):
        assert decode(c * 65536 + 109 * 256 + 126) == (c, -51, -34)


def test_missing_area_is_detected():
    source = {"fp": {"area": 1}, "tp": {"area": 2}}
    bins = [[1, -52, -34, 1e6], [3, -53, -41, 2e6]]
    verify(bins, source)
    with pytest.raises(ValueError):
        verify(bins[1:], source)
