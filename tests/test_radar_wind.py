import pytest

from scripts.radar_wind import decode


def test_wind_bins_keep_unknown_and_conserve_omissions():
    row = dict(key="a", optical_day="1970-01-01", current=dict(optical_km2=6, fn_km2=2))
    groups = [[102, 4, 1, 2, 0, -52, -36, 2], [199, 2, 1, 1, 0, -27, -17, 1]]
    a, b = decode(row, groups)[2]
    assert a[:2] == ["1970-01-01T01:00:00+00:00", 2]
    assert b[1] is None
    with pytest.raises(ValueError):
        decode(row, groups[:1])
    with pytest.raises(ValueError):
        decode(row, groups, {3})
