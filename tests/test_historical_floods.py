from parana_crecida import floodwater as fw
from scripts.historical_floods import ENDS, KEYS, choose
from scripts.validate_holdout import windows


def test_historical_windows_disjoint_from_pilot():
    pilot = windows(fw)
    periods = windows(fw, ENDS)
    assert len(periods) * len(set(KEYS)) == 48
    assert max(end for _, end in periods) < min(start for start, _ in pilot)


def test_selection_by_coverage_only():
    assert choose({}) is None
    assert choose({1: (.59, 5000), 2: (.60, 2000), 3: (.99, 1000)}) == 2
    assert choose({2: (.75, 1200), 1: (.70, 1200)}) == 1
