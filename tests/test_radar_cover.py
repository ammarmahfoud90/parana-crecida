"""Guard class denominators and preserve the original radar/optical footprint."""
import json
from pathlib import Path

from scripts.radar_errors import cases, check_cover


def test_historical_cover_matches_archive():
    cover = json.loads(Path("site/data/radar_cover.json").read_text())
    diagnostics = json.loads(Path("docs/radar-diagnostics.json").read_text())
    assert cover["scene_run"] == diagnostics["run"]
    assert cover["columns"] == ["code", "tn", "fp", "fn", "tp"]
    assert cover["scene"] == [
        [r["key"], r["day"], [
            [code, *(a[diagnostics["columns"].index(f"scl{code}")] for a in r["diag"])]
            for code in (4, 5, 6)
        ]] for r in diagnostics["rows"]
    ]
    reference = {(r["key"], r["optical_day"]): r for r in cases()}
    for source in ("prior", "scene"):
        rows = cover[source]
        assert len(rows) == len(reference)
        assert {(k, d) for k, d, _ in rows} == set(reference)
        for key, day, groups in rows:
            assert len({g[0] for g in groups}) == len(groups)
            for code, *areas in groups:
                assert code in range(10)
                assert len(areas) == 4 and min(areas) >= 0
            check_cover(reference[key, day], groups)
