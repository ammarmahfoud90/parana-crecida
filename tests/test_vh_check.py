import csv
import json

import pytest

from scripts.summarize_vh import ROOT, summarize, pct
from scripts.vh_check import CASES, CUTS


def test_comparison_matches_exports():
    assert pct(0, 0) == ""
    with (ROOT / "comparison.csv").open() as f:
        assert list(csv.DictReader(f)) == [
            {k: str(v) for k, v in row.items()} for row in summarize()
        ]


def test_matched_pixels_stay_fixed():
    for end in CASES:
        _, v = json.loads((ROOT / (end + ".json")).read_text())
        assert 0 <= v["tp25"] + v["fp25"] <= v["radar"] + .001
        assert 0 <= v["bare"] <= v["fp25"]
        assert 0 <= v["angle44"] <= v["fp25"]
        assert 0 <= v["tp44"] <= v["tp25"]
        for key in ("tp", "fp"):
            values = [v[f"{key}{cut}"] for cut in CUTS]
            assert values == sorted(values, reverse=True)
        for cut in CUTS:
            assert sum(v[f"{k}{cut}"] for k in ("tp","fp","fn")) <= v["paired"] + .001
            assert v[f"tp{cut}"] + v[f"fn{cut}"] == pytest.approx(
                v["tp25"] + v["fn25"], abs=.001)
