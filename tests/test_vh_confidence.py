import json

import numpy as np

from scripts.vh_confidence import CASES, classify
from scripts.summarize_confidence import ROOT, export


def test_confidence_rules():
    # Isolated and new, repeated, connected, and connected but penalized.
    ranks = classify(np.array([0,0,1,1,1,0]), np.array([0,1,0,0,0,1]),
                     np.array([9,9,9,4,4,0]), np.array([0,0,0,0,1,0]))
    assert list(ranks) == [1,2,3,2,1,3]


def test_recover_published_ranks_without_optical_reference(tmp_path):
    for day in CASES:
        _, stats, cells = json.loads((ROOT / (day+".json")).read_text())
        assert len({tuple(r[:2]) for r in cells}) == len(cells)
        codes = np.array([k for k,v in stats])
        flags = codes//1000
        assert (codes%10 <= 2).all()
        computed = classify(flags//8, flags//4%2, codes//100%10, flags//2%2)
        np.testing.assert_array_equal(computed, codes//10%10)
    path = tmp_path / "agreement.csv"
    export(path)
    assert path.read_text() == (ROOT/"agreement.csv").read_text()


def test_confidence_matches_historical_areas():
    import csv
    from pathlib import Path

    with Path("docs/corrientes-goya/history/corridor.csv").open() as f:
        history = {r["end"]:float(r["outside_km2"]) for r in csv.DictReader(f)
                   if r["status"] == "ok"}
    with (ROOT / "balance.csv").open() as f:
        checks = {r["end"]:r for r in csv.DictReader(f)}
    for day in CASES:
        _, stats, _ = json.loads((ROOT/(day+".json")).read_text())
        actual = sum(area for code,area in stats)
        assert abs(actual - float(checks[day]["regional_km2"])) < .001
        assert round(actual, 1) == history[day]
        assert (ROOT/(day+".tif")).stat().st_size > 0
        assert (Path("site/data/confidence")/(day+".png")).stat().st_size > 0
    assert (ROOT/"agreement.csv").read_bytes() == Path("site/data/confidence/agreement.csv").read_bytes()
