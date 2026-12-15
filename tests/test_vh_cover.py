from collections import defaultdict

import pytest

from scripts.summarize_cover import ROOT, records, table, export, percent
from scripts.vh_cover import CASES


def test_cover_outputs(tmp_path):
    assert percent(0, 0) == ""
    for name, rows in [("cover", table()), ("dates", table(True)), ("angles", table(True, True))]:
        path = tmp_path / (name + ".csv")
        export(path, rows)
        assert path.read_text() == (ROOT / path.name).read_text()


def test_cover_balance():
    area = defaultdict(float)
    for day, perm, zone, label, scl5, radar, optical, km2 in records():
        area[day, perm, radar, optical] += km2
    for day in CASES:
        assert area[day, 1, 1, 1] > 0
        assert area[day, 0, 1, 0] > 0
        for radar, optical, field in [(1,0,"radar_only"), (1,1,"both"),
                                      (0,1,"optical_only"), (0,0,"neither")]:
            measured = sum(r[field] for r in table(True, True)
                           if r["end"] == day and not r["permanent"])
            assert measured == pytest.approx(area[day, 0, radar, optical], abs=.0001)
