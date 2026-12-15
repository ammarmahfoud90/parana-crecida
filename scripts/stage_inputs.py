"""Freeze only validated public stages and matching radar windows for one reach."""
import json
from datetime import date, timedelta
from pathlib import Path

from ina_a5 import SeriesCache
from parana_crecida import thresholds
from parana_crecida.store import Store
from parana_crecida.validate import validate


def main(first=None):
    radar = json.loads(Path("site/data/floodwater.json").read_text())
    reach = next(r for r in radar["stretches"] if r["key"] == "corrientes_goya")
    dates = json.loads(Path("site/data/river_today.json").read_text())
    today = date.fromisoformat(dates["generated_at"][:10])
    first = first or date.fromisoformat(reach["observation"][0]["window_start"]) - timedelta(days=14)
    data = dict(mask=radar["mask_version"], reach=reach, as_of=str(today), stages={})
    with Store(":memory:") as db:
        db.load_gauges()
        db.load_observations(SeriesCache(Path("cache")))
        db.load_thresholds(thresholds.load_csv(Path("data/ina_thresholds.csv")))
        checks = validate(db, today=today)
        if not checks.ok:
            raise ValueError(checks.checks)
        for key in ("from", "to"):
            sid = reach[key]
            values = {str(v.day): round(v.value, 2) for v in db.series(sid, since=first)
                      if v.day < today and (sid, str(v.day)) not in checks.suspect}
            if not values:
                raise ValueError(f"Missing validated stages for {sid}")
            data["stages"][sid] = values
            items = sorted(values.items())
            for i in range(0, len(items), 45):
                print("STAGES", json.dumps([sid, items[i:i+45]]))
    Path("stage-inputs.json").write_text(json.dumps(data, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
