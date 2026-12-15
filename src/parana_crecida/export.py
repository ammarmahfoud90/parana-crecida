"""Export the site's data files from the store.

The export is the gate. It takes a :class:`~parana_crecida.validate.
ValidationResult` and refuses to write anything unless it passed, so a bad
day cannot reach the published page even by accident - the signature makes
"export without validating" impossible to write.

Writes are atomic (temp file then replace), so an interrupted run leaves the
previous file intact rather than a truncated one.

Nothing in the output is translated. Names are proper nouns and the rest are
stable keys (``branch``, ``flags``, ``status``) that the page turns into
Spanish or English. Keeping language out of the data means adding a third
language never touches the pipeline.
"""

from __future__ import annotations

import json
import logging
import os
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path

from ina_a5.observations import DEFAULT_TZ

from . import gauges as roster
from .store import GaugeToday, Store
from .thresholds import INA_ALERT_URL, Threshold, classify
from .validate import ValidationResult, freshness_note

log = logging.getLogger(__name__)

DEFAULT_SITE_DATA = Path("site/data")
RIVER_TODAY = "river_today.json"
WAVE = "wave.json"
DRIVERS = "drivers.json"
FLOODED = "flooded.json"
RIVER_STAGE = "river_stage.json"
TRACK = "track.json"
CSV_DIR = "csv"
AREA_STAGE = "area_stage.json"
EXPOSURE = "exposure.json"
FLOODWATER = "floodwater.json"

#: Bump when the shape changes, so a cached page can tell.
SCHEMA_VERSION = 1


class ExportBlocked(RuntimeError):
    """Validation failed, so nothing was written and the old data stands."""


@dataclass(frozen=True, slots=True)
class ExportResult:
    path: Path
    gauges: int
    with_official_thresholds: int
    last_data_day: date | None


def _round(value: float | None, places: int = 2) -> float | None:
    return None if value is None else round(value, places)


def gauge_payload(gauge: GaugeToday, threshold: Threshold | None) -> dict[str, object]:
    """One gauge as the page needs it."""
    return {
        "series_id": gauge.series_id,
        "name": gauge.name,
        "branch": gauge.branch,
        "tier": gauge.tier,
        "flags": list(gauge.flags),
        "unit": gauge.unit,
        "day": gauge.day.isoformat() if gauge.day else None,
        "value": _round(gauge.value),
        "change": _round(gauge.change),
        "change_days": gauge.change_days,
        "alert": _round(gauge.alert),
        "evacuation": _round(gauge.evacuation),
        "status": classify(gauge.value, threshold),
    }


def build_river_today(
    store: Store,
    thresholds: dict[str, Threshold],
    result: ValidationResult,
    *,
    now: datetime | None = None,
    today: date | None = None,
) -> dict[str, object]:
    """The river-today payload. Pure: builds the dict, writes nothing."""
    now = now or datetime.now(DEFAULT_TZ)
    today = today or now.date()
    gauges = store.river_today()
    last = store.last_data_day()
    source_dates = {t.source_date for t in thresholds.values() if t.source_date}

    return {
        "schema": SCHEMA_VERSION,
        "generated_at": now.isoformat(timespec="seconds"),
        "last_data_day": last.isoformat() if last else None,
        "data_age_days": (today - last).days if last else None,
        "freshness": freshness_note(last, today),
        "official_source_url": INA_ALERT_URL,
        "thresholds": {
            "source_date": max(source_dates).isoformat() if source_dates else None,
            "gauges_with_values": len(thresholds),
        },
        "validation": {
            "ok": result.ok,
            "warnings": [c.name for c in result.warnings],
        },
        "gauges": [gauge_payload(g, thresholds.get(g.series_id)) for g in gauges],
    }


def write_json(path: Path, payload: dict[str, object]) -> None:
    """Write JSON atomically, pretty enough that a diff is readable."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8", newline="\n") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=1, sort_keys=False)
        fh.write("\n")
    os.replace(tmp, path)


def _maybe_json(path: Path) -> dict | None:
    """Read a sibling export if it is there, else None.

    The verdict quotes the wave and the satellite, and both are written by
    exports that can legitimately be absent - a fresh checkout, or a run
    without an Earth Engine credential. A missing one costs a clause, not
    the page.
    """
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        log.warning("could not read %s for the verdict", path)
        return None


def export_river_today(
    store: Store,
    thresholds: dict[str, Threshold],
    result: ValidationResult,
    *,
    climatology_path: Path | None = None,
    out_dir: Path = DEFAULT_SITE_DATA,
    now: datetime | None = None,
    today: date | None = None,
) -> ExportResult:
    """Validate-then-write. Raises :class:`ExportBlocked` if the tests failed.

    On a block, nothing on disk changes, so whatever is already published
    stays published - with its own last-update date on the page, so a reader
    can see the data has not moved.
    """
    if not result.ok:
        names = ", ".join(c.name for c in result.failures)
        raise ExportBlocked(
            f"{len(result.failures)} data test(s) failed ({names}); "
            "nothing was exported and the last good data stands"
        )

    payload = build_river_today(store, thresholds, result, now=now, today=today)

    # The finding, alongside the readings it came from. It travels in this
    # file rather than its own so the page that leads with it does not have
    # to wait on a second request to know what to say.
    from . import frequency as fq
    from . import verdict as vd
    from .normalize import Climatology

    clim = Climatology.load(climatology_path or Path("data/climatology_parana.json"))
    periods = fq.load()
    built = vd.build(store, clim, periods=periods, today=today)
    payload["verdict"] = vd.payload(
        built,
        track=_maybe_json(out_dir / TRACK),
        flooded=_maybe_json(out_dir / FLOODWATER),
        rarity=vd.rarest(built, periods, store),
    )

    # How rare each reading is, beside how high it is. A percentile says
    # where today sits among past 29ths of October; a return period says
    # how big the flood is. Both are wanted and they often disagree.
    if periods:
        ladder = {g["series_id"]: g for g in periods["gauges"]}
        for gauge in payload["gauges"]:
            row = ladder.get(gauge["series_id"])
            gauge["return_period"] = fq.return_period_of(
                periods, gauge["series_id"], gauge.get("value")
            )
            gauge["record_max"] = row["record_max"] if row else None
            gauge["record_max_year"] = row["record_max_year"] if row else None
        payload["frequency"] = {
            "method": periods["method"],
            "built_on": periods["built_on"],
            "min_years": periods["min_years"],
            "note": periods["note"],
        }

    path = out_dir / RIVER_TODAY
    write_json(path, payload)
    log.info("exported %d gauges to %s", len(payload["gauges"]), path)  # type: ignore[arg-type]
    return ExportResult(
        path=path,
        gauges=len(payload["gauges"]),  # type: ignore[arg-type]
        with_official_thresholds=len(thresholds),
        last_data_day=store.last_data_day(),
    )


def export_wave(
    store: Store,
    result: ValidationResult,
    *,
    chain_path: Path | None = None,
    climatology_path: Path | None = None,
    travel_times_path: Path | None = None,
    out_dir: Path = DEFAULT_SITE_DATA,
    window_days: int | None = None,
    now: datetime | None = None,
    today: date | None = None,
) -> ExportResult:
    """Validate-then-write the wave view, behind the same gate.

    Returns a result whose ``gauges`` counts the gauges on the chain, which
    is fewer than the river-today view: a gauge with no trustworthy river
    position cannot be placed on a distance axis.
    """
    # Imported here: the wave analysis pulls in scipy, and the river-today
    # export should not pay for that.
    from . import chain as ch
    from .lag import DEFAULT_TABLE, load_table
    from .normalize import Climatology
    from .wave import WINDOW_DAYS, analyse, build_payload

    if not result.ok:
        names = ", ".join(c.name for c in result.failures)
        raise ExportBlocked(
            f"{len(result.failures)} data test(s) failed ({names}); "
            "nothing was exported and the last good data stands"
        )

    nodes = ch.load_chain(chain_path or ch.DEFAULT_CHAIN)
    if not nodes:
        raise ExportBlocked(
            "no river chain, so nothing can be placed by distance; "
            "run `crecida chain --rederive`"
        )

    clim = Climatology.load(climatology_path or Path("data/climatology_parana.json"))
    # The frozen table, not a fresh measurement: the scheduled run's cache
    # holds about a year, which is plenty for the crests the plot shows and
    # nowhere near enough for a lag distribution.
    analysis = analyse(
        store,
        clim,
        nodes,
        window_days=window_days or WINDOW_DAYS,
        today=today,
        suspect=result.suspect,
        travel_times=load_table(travel_times_path or DEFAULT_TABLE),
    )
    payload = build_payload(analysis, now=now)
    path = out_dir / WAVE
    write_json(path, payload)
    log.info("exported %d chain gauges to %s", len(analysis.gauges), path)
    return ExportResult(
        path=path,
        gauges=len(analysis.gauges),
        with_official_thresholds=0,
        last_data_day=store.last_data_day(),
    )


def export_drivers(
    store: Store,
    result: ValidationResult,
    *,
    climatology_path: Path | None = None,
    oni_path: Path | None = None,
    snapshot_path: Path | None = None,
    rainfall_path: Path | None = None,
    out_dir: Path = DEFAULT_SITE_DATA,
    now: datetime | None = None,
    today: date | None = None,
) -> ExportResult:
    """Validate-then-write the upstream drivers, behind the same gate."""
    from .drivers import DEFAULT_ONI, build_payload, load_oni
    from .normalize import Climatology
    from .rainfall import DEFAULT_TABLE as RAIN_TABLE
    from .rainfall import load_table as load_rain
    from .thresholds import DEFAULT_SNAPSHOT, load_snapshot

    if not result.ok:
        names = ", ".join(c.name for c in result.failures)
        raise ExportBlocked(
            f"{len(result.failures)} data test(s) failed ({names}); "
            "nothing was exported and the last good data stands"
        )

    clim = Climatology.load(climatology_path or Path("data/climatology_parana.json"))
    payload = build_payload(
        store,
        clim,
        oni=load_oni(oni_path or DEFAULT_ONI),
        snapshot=load_snapshot(snapshot_path or DEFAULT_SNAPSHOT),
        rain=load_rain(rainfall_path or RAIN_TABLE),
        now=now,
        today=today,
    )
    path = out_dir / DRIVERS
    write_json(path, payload)
    log.info("exported %d driver gauges to %s", len(payload["gauges"]), path)
    return ExportResult(
        path=path,
        gauges=len(payload["gauges"]),  # type: ignore[arg-type]
        with_official_thresholds=0,
        last_data_day=store.last_data_day(),
    )


def export_river_stage(
    store: Store,
    result: ValidationResult,
    *,
    climatology_path: Path | None = None,
    out_dir: Path = DEFAULT_SITE_DATA,
    now: datetime | None = None,
    today: date | None = None,
) -> ExportResult:
    """Validate-then-write the daily river colour, behind the same gate.

    This is the one layer on the map that moves every day. The radar
    overlays are twelve-day composites that need Earth Engine, so they are
    rendered when a credential is present; this is built from the store on
    every run, which is why it is the map's default.
    """
    from .normalize import Climatology
    from . import riverstage as rs

    if not result.ok:
        names = ", ".join(c.name for c in result.failures)
        raise ExportBlocked(
            f"{len(result.failures)} data test(s) failed ({names}); "
            "nothing was exported and the last good data stands"
        )

    clim = Climatology.load(climatology_path or Path("data/climatology_parana.json"))
    payload = rs.build(store, clim, today=today, suspect=result.suspect)
    payload["generated_at"] = (now or datetime.now(DEFAULT_TZ)).isoformat(
        timespec="seconds"
    )
    if not payload["anchors"]:
        raise ExportBlocked(
            "no gauge on the river has a usable series, so the daily river "
            "colour would be blank"
        )
    path = out_dir / RIVER_STAGE
    write_json(path, payload)
    log.info(
        "exported %d anchors over %d days to %s",
        len(payload["anchors"]), len(payload["days"]), path,
    )
    return ExportResult(
        path=path,
        gauges=len(payload["anchors"]),
        with_official_thresholds=0,
        last_data_day=store.last_data_day(),
    )


def export_track(
    store: Store,
    result: ValidationResult,
    *,
    climatology_path: Path | None = None,
    skill_path: Path | None = None,
    out_dir: Path = DEFAULT_SITE_DATA,
    now: datetime | None = None,
    today: date | None = None,
) -> ExportResult:
    """Validate-then-write the arrival projections, behind the same gate.

    The measured accuracy travels with the projection, always. This is the
    one forward-looking thing on the site, and a projection published
    without its own track record invites the reader to supply a confidence
    nobody measured. On the record since 1998 the actual crest landed
    inside the published window about a quarter of the time.
    """
    from . import backtest as bt
    from . import track as tr
    from .normalize import Climatology

    if not result.ok:
        names = ", ".join(c.name for c in result.failures)
        raise ExportBlocked(
            f"{len(result.failures)} data test(s) failed ({names}); "
            "nothing was exported and the last good data stands"
        )

    clim = Climatology.load(climatology_path or Path("data/climatology_parana.json"))
    front = tr.build(store, clim, today=today, suspect=result.suspect)
    payload = tr.payload(front, today=today)
    payload["generated_at"] = (now or datetime.now(DEFAULT_TZ)).isoformat(
        timespec="seconds"
    )
    skill = bt.load(skill_path or bt.DEFAULT_OUT)
    if not skill:
        raise ExportBlocked(
            "no backtest to publish beside the projections; run "
            "`crecida backtest`. A projection without its measured accuracy "
            "is not publishable here"
        )
    payload["skill"] = skill
    path = out_dir / TRACK
    write_json(path, payload)
    log.info(
        "exported %d projections to %s", len(payload["projections"]), path
    )
    return ExportResult(
        path=path,
        gauges=len(payload["projections"]),
        with_official_thresholds=0,
        last_data_day=store.last_data_day(),
    )


def _write_csv(path: Path, header: list[str], rows) -> int:
    """Write a CSV atomically, the way the JSON writers do."""
    import csv

    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    count = 0
    with tmp.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(header)
        for row in rows:
            writer.writerow(row)
            count += 1
    os.replace(tmp, path)
    return count


def export_csv(
    store: Store,
    result: ValidationResult,
    *,
    climatology_path: Path | None = None,
    out_dir: Path = DEFAULT_SITE_DATA,
    window_days: int = 180,
    today: date | None = None,
) -> dict[str, int]:
    """The same measurements as the site, in the format people analyse in.

    The pages read JSON because a browser does. Anyone who wants to check
    the work, or use it in their own basin, wants columns - and asking a
    hydrologist to parse nested JSON to get a stage series is a way of not
    really publishing it.

    Three files, each the whole of one thing:

    - ``river_daily.csv`` - every gauge, every day, level and percentile.
    - ``flooded_area.csv`` - every stretch, every satellite pass, with
      the validation score behind each stretch's figures.
    - ``travel_times.csv`` - every leg, with the spread and how many floods
      it was measured over.

    The stage file covers the published window rather than the full record.
    The record runs to 1884 and is 950,000 rows; that belongs in the
    repository's DuckDB store, not in a file a page links to.
    """
    from . import chain as ch
    from .lag import DEFAULT_TABLE as LAG_TABLE
    from .lag import load_table as load_lags
    from .normalize import Climatology

    if not result.ok:
        names = ", ".join(c.name for c in result.failures)
        raise ExportBlocked(
            f"{len(result.failures)} data test(s) failed ({names}); "
            "nothing was exported and the last good data stands"
        )

    today = today or datetime.now(DEFAULT_TZ).date()
    start = today - timedelta(days=window_days)
    clim = Climatology.load(climatology_path or Path("data/climatology_parana.json"))
    nodes = {n.series_id: n for n in ch.load_chain()}
    out = out_dir / CSV_DIR
    written: dict[str, int] = {}

    # Readings this run's validation called impossible. A severity that
    # cannot change an outcome is a comment: 78.91 m at Libertador was
    # detected, correctly classified as an isolated glitch rather than
    # grounds for blocking the export, and then published here anyway,
    # with a day-of-year percentile of 100 attached to it.
    suspect = result.suspect
    dropped = 0

    def river_rows():
        nonlocal dropped
        for gauge in roster.GAUGES:
            node = nodes.get(gauge.series_id)
            for value in store.series(gauge.series_id, since=start):
                if (gauge.series_id, value.day.isoformat()) in suspect:
                    log.warning(
                        "left out of river_daily.csv: %s %s = %g, outside the "
                        "range its unit allows",
                        gauge.series_id, value.day, value.value,
                    )
                    dropped += 1
                    continue
                pct = clim.percentile_of(gauge.series_id, value.day, value.value)
                yield [
                    value.day.isoformat(),
                    gauge.series_id,
                    gauge.name,
                    gauge.branch,
                    "" if node is None else round(node.river_km, 1),
                    round(value.value, 2),
                    gauge.unit,
                    "" if pct is None else round(pct, 1),
                    " ".join(sorted(gauge.flags)),
                ]

    written["river_daily.csv"] = _write_csv(
        out / "river_daily.csv",
        # `value` and `unit`, not `level_m`. The column was named for
        # metres and carried m3/s for the five discharge series - 8,800 in
        # a column whose name asserts it is a river height. A CSV is the
        # copy that gets downloaded and analysed, so the header has to say
        # what the number is.
        ["day", "series_id", "gauge", "branch", "river_km", "value", "unit",
         "percentile_for_day_of_year", "flags"],
        river_rows(),
    )

    # The water surface as published, not the superseded table. A CSV is
    # the copy that gets downloaded, cited and kept, so it is the last
    # place an old measurement should survive - and each row carries the
    # score of the stretch it came from, because a figure that travels
    # without its evidence stops being a measurement.
    surface = _maybe_json(out_dir / FLOODWATER) or {}

    def flood_rows():
        for stretch in surface.get("stretches", []):
            days = stretch.get("days") or []
            water = stretch.get("water_km2") or []
            flood_only = stretch.get("flood_km2") or []
            for index, day in enumerate(days):
                if index >= len(water) or water[index] is None:
                    continue
                beyond = flood_only[index] if index < len(flood_only) else None
                yield [
                    day, stretch["key"], stretch["from_name"], stretch["to_name"],
                    round(water[index], 1),
                    None if beyond is None else round(beyond, 1),
                    stretch.get("iou"), stretch.get("recall"),
                    stretch.get("precision"),
                ]

    written["flooded_area.csv"] = _write_csv(
        out / "flooded_area.csv",
        ["day", "stretch", "from_gauge", "to_gauge", "water_km2",
         "beyond_permanent_km2", "iou", "recall", "precision"],
        flood_rows(),
    )

    def lag_rows():
        for row in load_lags(LAG_TABLE):
            yield [
                row["from_name"], row["to_name"], row["km"],
                row.get("median_days"), row.get("p25_days"), row.get("p75_days"),
                row.get("correlation_days"), row.get("n"),
                row.get("resolution_limited"),
            ]

    written["travel_times.csv"] = _write_csv(
        out / "travel_times.csv",
        ["from_gauge", "to_gauge", "km", "median_days", "p25_days", "p75_days",
         "cross_correlation_days", "floods_matched", "resolution_limited"],
        lag_rows(),
    )

    log.info("csv: %s", ", ".join(f"{k} {v} rows" for k, v in written.items()))
    if dropped:
        log.warning("%d reading(s) left out as out of range; see the warnings "
                    "above for which", dropped)
    return written


def _stage_correlation(
    store: Store, raw: dict, key: str, field: str = "km2"
) -> float | None:
    """Correlation between a stretch's water area and its downstream gauge.

    ``None`` where there are too few passes with a matching reading to say
    anything - which is different from zero, and is published as such.

    Computed from the raw table rather than the summary, so a stretch that
    publishes no area still publishes this. That is deliberate: it is the
    evidence for the refusal. The Delta's -0.44 is the reason it shows a
    picture and claims no number, and a reader should be able to see the
    number that decided it.
    """
    from . import flooded as fl

    corridor = next((c for c in fl.load_corridors() if c.key == key), None)
    source = next((s for s in raw.get("stretches", []) if s["key"] == key), None)
    if corridor is None or source is None or not source.get(field):
        return None
    levels = {v.day.isoformat(): v.value for v in store.series(corridor.to_id)}
    pairs = [
        (levels[day], km2)
        for day, km2 in zip(source["days"], source[field])
        if day in levels
    ]
    if len(pairs) < 8:
        return None
    try:
        import numpy as np
    except ImportError:  # pragma: no cover - numpy is a runtime dependency
        return None
    matrix = np.corrcoef([p[0] for p in pairs], [p[1] for p in pairs])
    value = float(matrix[0, 1])
    return None if value != value else round(value, 2)


def export_area_stage(
    result: ValidationResult,
    *,
    source_path: Path | None = None,
    out_dir: Path = DEFAULT_SITE_DATA,
    publish: bool = False,
) -> ExportResult | None:
    """Publish how well a river level predicts flooded area.

    Frozen input: it needs Earth Engine and ten years of satellite passes,
    so it is built by ``scripts/area_stage_history.py`` and committed, the
    way the travel times and the backtest are.

    **It does not publish at present.** The 398 observations behind it were
    measured with the per-stretch VV mask, which has since been scored
    against optical water at an IoU of 0.59 and replaced. The finding it
    produced - that area at a given stage scatters by about 55% - was a
    statement about the river, and some unknown part of it was a statement
    about the mask. It has to be measured again on the current mask before
    it can be quoted, and until then it is withdrawn rather than left on
    the page with a caveat nobody reads.
    """
    from . import areastage

    if not publish:
        log.info("area-against-stage is withdrawn pending re-measurement")
        return None

    if not result.ok:
        names = ", ".join(c.name for c in result.failures)
        raise ExportBlocked(
            f"{len(result.failures)} data test(s) failed ({names}); "
            "nothing was exported and the last good data stands"
        )

    payload = areastage.build(areastage.load(source_path or areastage.DEFAULT_SOURCE))
    if not payload:
        log.info("no area-against-stage record; the section stays hidden")
        return None
    path = out_dir / AREA_STAGE
    write_json(path, payload)
    log.info(
        "exported %d area-against-stage observations (r=%s) to %s",
        payload["n"], payload["r"], path,
    )
    return ExportResult(
        path=path,
        gauges=payload["n"],
        with_official_thresholds=0,
        last_data_day=None,
    )


def export_exposure(
    result: ValidationResult,
    *,
    source_path: Path | None = None,
    out_dir: Path = DEFAULT_SITE_DATA,
    publish: bool = False,
) -> ExportResult | None:
    """Publish who lives where the water is.

    Frozen input: it needs Earth Engine and the population grid, so it is
    built locally and committed. Absent, the page shows no exposure.

    The first version of this counted 97,498 people under water near
    Posadas on a single June day - the thresholded VV mask had read a city
    of smooth tarmac as a lake.

    This used to say that the change-detection mask cannot do that, a
    street being dark in August and dark in June, and called it the
    clearest argument for the method there is. Change detection was
    rejected, so that argument now defends nothing that runs: the live mask
    is an absolute VH threshold, which has no structural defence against a
    smooth dry surface falling below it. ``exposure`` records the same
    failure on a VH mask - "a different band, the same city, the same
    failure" - so this is measured, not hypothetical.

    What would actually defend it is a settlement mask, which does not
    exist yet. Until it does, the sensible thing is what happens here:
    nothing publishes.
    """
    from . import exposure as ex

    if not result.ok:
        names = ", ".join(c.name for c in result.failures)
        raise ExportBlocked(
            f"{len(result.failures)} data test(s) failed ({names}); "
            "nothing was exported and the last good data stands"
        )

    if not publish:
        # Refuses by default, and the module docstring holds the series
        # that earned the refusal: a city read as a lake on one pass, and
        # a people-count that falls while the flood triples. Passing
        # publish=True is a deliberate act, to be taken once a settlement
        # mask exists and the series has been measured again.
        log.info("exposure is not published; see parana_crecida.exposure")
        return None

    payload = ex.load(source_path or ex.DEFAULT_TABLE)
    if not payload or not payload.get("series"):
        log.info("no exposure record; the section stays hidden")
        return None
    path = out_dir / EXPOSURE
    write_json(path, payload)
    latest = payload.get("latest") or {}
    log.info(
        "exported exposure: %s people latest, %d composites -> %s",
        f"{latest.get('people', 0):,}", len(payload["series"]), path,
    )
    return ExportResult(
        path=path,
        gauges=len(payload["series"]),
        with_official_thresholds=0,
        last_data_day=None,
    )


#: The lowest IoU against optical water at which a stretch's area is
#: published. Below it the series is still measured and still stored; it
#: just does not get to be a number on a page.
SKILL_FLOOR = 0.45


#: How many of the lowest cycles the "driest pass" comparison is taken over.
#: One was not enough. The published low was a single cycle in which the
#: mask lost half the permanent channel of two adjacent corridors - a
#: 9.8-sigma outlier in a quantity otherwise stable to 1.5% - and the front
#: page's "+87%" and "5.9 times as much" were both measured against it.
#: ``min`` over a series with one bad row is not a statistic. Three cycles
#: and the median of them survives one such failure; it does not survive
#: two, which is what the coverage test in floodwater is now for.
ANCHOR_CYCLES = 3


def _anchor_cycles(river: list[dict]) -> dict:
    """``latest``, ``lowest`` and ``highest``, none of them a single cycle.

    ``lowest`` and ``highest`` are the median of the ``ANCHOR_CYCLES``
    lowest and highest cycles rather than the extreme one, and each carries
    the days it was taken from so a reader can see what it rests on.
    """
    if not river:
        return {"latest": None, "lowest": None, "highest": None}

    def anchor(rows: list[dict]) -> dict:
        taken = rows[:ANCHOR_CYCLES]
        middle = taken[len(taken) // 2]
        return {
            "day": middle["day"],
            "water_km2": middle["water_km2"],
            "flood_km2": middle["flood_km2"],
            "over_cycles": [r["day"] for r in sorted(taken, key=lambda r: r["day"])],
        }

    by_water = sorted(river, key=lambda r: r["water_km2"])
    return {
        "latest": river[-1],
        "lowest": anchor(by_water),
        "highest": anchor(list(reversed(by_water))),
    }


#: Share of the series' own median channel detection below which a cycle is
#: not believed. The permanent channel is a fixed mask over a river that is
#: wet in every cycle, so water detected inside it should be close to
#: constant - and across the published record it is, to 1.5%. One cycle sat
#: 14% below, having lost half the permanent channel of two adjacent
#: corridors at once, which is what an unobserved swath looks like and not
#: what a river does. That cycle became the published "driest pass on the
#: record" and the front page measured two comparisons against it.
#:
#: This is the plausibility test the superseded pipeline wrote and never
#: reached: flooded.MIN_PLAUSIBLE_FRACTION was only consumed by
#: area_series(floor_km2=...) while build() went through composite_series,
#: so it has never run. Same reasoning, applied where the series is
#: assembled, and against the series' own median rather than against JRC.
MIN_CHANNEL_FRACTION = 0.9


def _implausible(rows: list[dict]) -> tuple[list[dict], list[dict]]:
    """Split a river series into believable cycles and rejected ones.

    Judged on water detected *inside* the permanent channel, which is
    ``water_km2 - flood_km2``. That quantity has no business moving: the
    channel mask is fixed geometry over a river that never leaves it. A
    cycle that cannot find the river did not measure the flood either.
    """
    if len(rows) < 3:
        return rows, []
    channel = sorted(r["water_km2"] - r["flood_km2"] for r in rows)
    median = channel[len(channel) // 2]
    if median <= 0:
        return rows, []
    kept, rejected = [], []
    for row in rows:
        share = (row["water_km2"] - row["flood_km2"]) / median
        if share < MIN_CHANNEL_FRACTION:
            rejected.append({
                "day": row["day"],
                "reason": "channel detection implausible",
                "channel_share_of_median": round(share, 3),
            })
        else:
            kept.append(row)
    return kept, rejected


def _river_series(
    payload: dict, publishing: set[str]
) -> tuple[list[dict], list[dict], str | None]:
    """The union-measured river series, what it rejected, and why not.

    A stored row is used only when it was measured over the same set of
    stretches that publishes now, so a change to the publishing rule cannot
    leave a whole-river total standing for a reach that no longer belongs
    in it.
    """
    if payload.get("partial"):
        return [], [], (
            "the water record is part-way through being re-measured, so there "
            "is no whole-river figure to publish yet."
        )
    rows = payload.get("river")
    if not rows:
        return [], [], (
            "the whole-river total is measured over the dissolved union of the "
            "corridors, which this record does not yet carry; the corridors "
            "overlap by 17.7% of their summed area, so the stretches below "
            "cannot be added up. Run `crecida floodwater` to measure it."
        )
    usable = [r for r in rows if set(r.get("stretches") or []) == publishing]
    if not usable:
        return [], [], (
            "the whole-river total was measured over a different set of "
            "stretches from the one publishing now, so it does not describe "
            "this reach. Run `crecida floodwater` to measure it again."
        )
    kept, rejected = _implausible(sorted(usable, key=lambda r: r["day"]))
    for bad in rejected:
        log.warning("cycle %s rejected: channel detection at %.0f%% of the "
                    "series median", bad["day"],
                    100 * bad["channel_share_of_median"])
    if not kept:
        return [], rejected, (
            "no cycle in this record found enough of the river's own permanent "
            "channel to be believed. Something is wrong with the mask or with "
            "the coverage, not with the river."
        )
    return kept, rejected, None


def _mask_skill(path: Path | None = None) -> dict:
    path = path or Path("data/mask_skill.json")
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def export_floodwater(
    result: ValidationResult,
    *,
    source_path: Path | None = None,
    skill_path: Path | None = None,
    out_dir: Path = DEFAULT_SITE_DATA,
    store: Store | None = None,
) -> ExportResult | None:
    """Publish the water surface measured by the validated mask.

    This is the product. Everything else on the site is either the ground
    truth behind it or a limit on it.

    Frozen input, like the rest of the Earth Engine work: built locally and
    committed, because a daily Actions run has no Earth Engine credential.

    The whole-river total is computed here rather than in the page, for one
    reason: a stretch with no reading on a given cycle must not be read as
    zero water. A cycle counts toward the total only where every stretch
    reported, and the count of stretches behind each total is published so
    that a gap is visible instead of looking like a drop in the river.
    """
    from . import floodwater as fw

    if not result.ok:
        names = ", ".join(c.name for c in result.failures)
        raise ExportBlocked(
            f"{len(result.failures)} data test(s) failed ({names}); "
            "nothing was exported and the last good data stands"
        )

    payload = fw.load(source_path or Path("data/floodwater.json"))
    measured = payload.get("stretches") or []
    if not measured:
        log.info("no water record; the page shows nothing")
        return None

    # What publishes, and why.
    #
    # The old rule was calibration: does a per-stretch VV threshold
    # reproduce JRC permanent water during the 2021 bajante? That asks
    # about the channel at low flow, which is the one thing this is not
    # for, and it withheld the two gorge stretches for failing it. Scored
    # against optical water on a flood date they are the best two reaches
    # on the river, at 0.83 and 0.90. They were never bad measurements;
    # the old test was the wrong test.
    #
    # The rule now is the measurement itself. A stretch publishes when it
    # has been scored against optical water and clears the floor. A stretch
    # that has never been scored does not publish, however plausible it
    # looks, and the reason travels with it to the page.
    skill = _mask_skill(skill_path)
    scores = {row["key"]: row for row in (skill.get("stretches") or [])}

    stretches, withheld = [], []
    for row in measured:
        score = scores.get(row["key"])
        iou = (score or {}).get("now", {}).get("iou")
        bare = {k: v for k, v in row.items()
                if k not in ("days", "water_km2", "flood_km2")}
        if score is None:
            withheld.append(bare | {"withheld": "never scored against optical water"})
            continue
        if iou is None or iou < SKILL_FLOOR:
            withheld.append(bare | {"withheld": "scored below the floor", "iou": iou})
            continue
        stretches.append(row | {"iou": iou, "recall": score["now"]["recall"],
                                "precision": score["now"]["precision"]})

    # How each published stretch moves with the river, for the live mask.
    #
    # Every stage correlation this project has published belonged to the
    # superseded VV product, because _stage_correlation was only ever
    # called from export_flooded. So the mask that ships had no published
    # relation to the gauge record at all - neither as corroboration nor
    # as the explicit non-corroboration the project intends it to be.
    #
    # It is context, not validation: extent at a given stage depends on
    # topography, channel-floodplain connectivity, vegetation and whether
    # the wave is rising or falling, so a weak or reach-dependent
    # correlation is the expected result and not a defect. What it does
    # catch is a reach measuring something that is not the river at all.
    if store is not None:
        for stretch in stretches:
            stretch["stage_correlation"] = _stage_correlation(
                store, payload, stretch["key"], field="water_km2")
    if not stretches:
        log.info("nothing scored well enough to publish")
        return None

    # The river-wide series, taken from the union measurement rather than
    # summed across stretches.
    #
    # The corridors are 20 km buffers around centrelines that meet at a
    # gauge, so each neighbouring pair overlaps in a 20 km-radius region
    # centred on the river - 9,889 km2 over the eight that publish, 17.7%
    # of their summed area, all of it channel. Adding the per-stretch
    # figures counted that ground twice, in the headline, in the map frame
    # captions and in the film captions alike. Two of those agreeing with
    # each other was once read as a cross-check; they agreed because they
    # made the same mistake.
    #
    # There is no arithmetic that recovers the union figure from the
    # per-stretch ones, so where the union has not been measured this
    # publishes no river-wide total at all and says why. A figure known to
    # be 7% too high is worse than an absent one, and the stretches below
    # are unaffected: each is measured over its own corridor, which is the
    # geometry its validation score belongs to.
    river, rejected, unavailable = _river_series(
        payload, {s["key"] for s in stretches})
    anchors = _anchor_cycles(river)

    out = {
        "schema": payload.get("schema", 2),
        "note": payload.get("note"),
        "method": payload.get("method"),
        "vh_threshold_db": payload.get("vh_threshold_db"),
        "hand_limit_m": payload.get("hand_limit_m"),
        "window_days": payload.get("window_days"),
        "mask_version": payload.get("mask_version"),
        "window": payload.get("window"),
        "min_coverage": payload.get("min_coverage"),
        "skill": skill or payload.get("skill") or fw.SKILL,
        "skill_floor": SKILL_FLOOR,
        "fetched_on": payload.get("fetched_on"),
        "corridor_km2": payload.get("union_corridor_km2"),
        "corridor_note": payload.get("union_note"),
        "river_km": round(sum(s.get("river_km") or 0 for s in stretches), 1),
        "withheld": withheld,
        "stage_correlation_note": (
            "How each stretch's water area moves with the stage at the gauge "
            "below it, over the published cycles. Context, not validation: "
            "extent at a given stage depends on topography, connectivity, "
            "vegetation and whether the wave is rising or falling, so a weak "
            "correlation is expected. A negative one means the reach is "
            "measuring something that is not the river."
        ),
        "river": river,
        "river_unavailable": unavailable,
        "river_gaps": (payload.get("river_gaps") or []) + rejected,
        **anchors,
        "stretches": stretches,
    }
    path = out_dir / FLOODWATER
    write_json(path, out)
    if unavailable:
        log.warning("no whole-river total: %s", unavailable)
    log.info(
        "exported %d stretches, %d union-measured cycles, %d withheld -> %s",
        len(stretches), len(river), len(withheld), path,
    )
    return ExportResult(
        path=path,
        gauges=len(stretches),
        with_official_thresholds=0,
        last_data_day=None,
    )


def export_flooded(
    store: Store,
    result: ValidationResult,
    *,
    flooded_path: Path | None = None,
    out_dir: Path = DEFAULT_SITE_DATA,
    now: datetime | None = None,
    today: date | None = None,
    publish: bool = False,
) -> ExportResult | None:
    """The superseded per-stretch VV view. **It does not publish.**

    This is the method the site shipped with: a fixed VV threshold per
    stretch, calibrated so that the mask reproduced JRC permanent water
    during the 2021 bajante. Scored against Sentinel-2 optical water on a
    flood date it reaches an IoU of 0.59 where the VH mask reaches 0.69,
    and it was replaced.

    It nonetheless went on running in the daily job, committing
    ``data/flooded.json`` and writing ``site/data/flooded.json`` - a file
    no page fetches and which is served at a public URL carrying a
    different area for the same stretch on a nearby date: 1,644.7 km2
    against the live mask's 1,691.9. Two published figures for one
    quantity, by two methods, with nothing saying which is which.

    So it is withheld by default, the same way the exposure and
    area-against-stage records are, and for the same reason: the code and
    the measurement are worth keeping, and publishing them is not.

    What is kept, deliberately: ``flooded.water_mask`` is still what
    ``scripts/validate_mask.py`` scores the new mask against, so the
    head-to-head comparison stays reproducible; and the committed
    ``data/flooded.json`` stays as a frozen record, because its
    per-stretch stage correlations are the evidence behind the Delta's
    refusal and the method page cites them.
    """
    from .flooded import DEFAULT_TABLE as FLOOD_TABLE
    from .flooded import load_table, stale_days, summarise

    # The gate first, always. Stamping is still a write to the published
    # directory, and nothing may change there while the data tests are
    # failing - a gate that blocks and then edits the site is worse than no
    # gate, because the page goes wrong and the run goes red together,
    # which reads as one fault.
    if not result.ok:
        names = ", ".join(c.name for c in result.failures)
        raise ExportBlocked(
            f"{len(result.failures)} data test(s) failed ({names}); "
            "nothing was exported and the last good data stands"
        )

    if not publish:
        # A file already served at a public URL cannot be un-served by
        # ceasing to write it, so an existing one is stamped rather than
        # left looking current. Deleting it would take the per-stretch
        # stage correlations with it, and the method page cites them as the
        # evidence behind the Delta's refusal.
        path = out_dir / FLOODED
        if path.exists():
            stale = _maybe_json(path) or {}
            if not stale.get("superseded"):
                stale["superseded"] = (
                    "This is the per-stretch VV mask the site shipped with. "
                    "Scored against Sentinel-2 optical water on a flood date "
                    "it reaches an IoU of 0.59 where the VH mask in "
                    "floodwater.json reaches 0.69, and it was replaced. No "
                    "page reads this file. Its areas are not comparable with "
                    "floodwater.json's and must not be quoted as current; "
                    "what it is kept for is stage_correlation, which is the "
                    "evidence behind the reaches that publish no figure."
                )
                stale["stale_days"] = None
                write_json(path, stale)
                log.info("stamped %s as superseded", path)
        log.info("the superseded VV view is not published; "
                 "see parana_crecida.export.export_flooded")
        return None

    if not result.ok:
        names = ", ".join(c.name for c in result.failures)
        raise ExportBlocked(
            f"{len(result.failures)} data test(s) failed ({names}); "
            "nothing was exported and the last good data stands"
        )

    raw = load_table(flooded_path or FLOOD_TABLE)
    stretches = summarise(raw) if raw else []

    # How well each stretch's measured area moves with the river, published
    # rather than left for a reader to assume.
    #
    # Calibration asks whether the threshold reproduces JRC over low water.
    # Every stretch here passed that, La Paz to Parana best of all at 1.2%.
    # It does not ask whether the series that follows carries a flood, and
    # on that stretch it does not: the area at stage 2.86 m and at 2.82 m
    # differs by 57%, which is scatter, and its true response is the
    # smallest on the river - 1.6 times the bajante against 3.2 at
    # Corrientes to Goya. Small signal, large noise, no correlation.
    #
    # The number goes on the page beside the area so that "this stretch
    # barely moved" can be read as "we cannot tell here" rather than as a
    # statement about the flood.
    for stretch in stretches:
        stretch["stage_correlation"] = _stage_correlation(store, raw, stretch["key"])

    # Attach the stage at each gauge on each pass date. Radar says how wide,
    # the gauge says how high, and neither is much use without the other.
    for stretch in stretches:
        levels: dict[str, list[float | None]] = {}
        for role in ("from", "to"):
            series_id = None
            for s in raw.get("stretches", []):
                if s["key"] == stretch["key"]:
                    series_id = s.get(role) or _corridor_gauge(stretch, role)
            if series_id is None:
                continue
            by_day = {v.day.isoformat(): round(v.value, 2) for v in store.series(series_id)}
            levels[role] = [by_day.get(d) for d in stretch.get("days", [])]
        stretch["levels"] = levels

    payload = {
        "schema": 1,
        "generated_at": (now or datetime.now(DEFAULT_TZ)).isoformat(timespec="seconds"),
        "source": raw.get("source"),
        "method": raw.get("method"),
        "note": raw.get("note"),
        "fetched_on": raw.get("fetched_on"),
        "stale_days": stale_days(raw, today) if raw else None,
        "window": raw.get("window"),
        "stretches": stretches,
    }
    path = out_dir / FLOODED
    write_json(path, payload)
    log.info("exported %d stretches to %s", len(stretches), path)
    return ExportResult(
        path=path,
        gauges=len(stretches),
        with_official_thresholds=0,
        last_data_day=store.last_data_day(),
    )


def _corridor_gauge(stretch: dict, role: str) -> str | None:
    """The series id behind a stretch end, read from the frozen corridors."""
    from .flooded import load_corridors

    for corridor in load_corridors():
        if corridor.key == stretch.get("key"):
            return corridor.from_id if role == "from" else corridor.to_id
    return None


#: Static reference layers for the map. They change only when the gauge
#: roster or the chain does, so they are built once and published, not
#: regenerated nightly.
MAP_LAYERS = ("gauges.geojson", "departamentos.geojson")


def map_layers_present(out_dir: Path = DEFAULT_SITE_DATA) -> list[str]:
    """Which map layers are missing from the published directory.

    The map fetches these by relative path from the site, so one written to
    the repository's data/ directory instead is simply never found -- and
    the map renders without gauges or departamento lines while otherwise
    looking entirely healthy.
    """
    return [name for name in MAP_LAYERS if not (out_dir / name).exists()]
