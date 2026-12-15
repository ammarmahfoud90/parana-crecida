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
