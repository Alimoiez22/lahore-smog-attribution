"""`python -m smog.cli data`, `... results` and `... posthoc`."""

from __future__ import annotations

import argparse
import os
import sys
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
from dotenv import load_dotenv

from smog import fires, manifest, pm25, weather
from smog.config import ROOT, Settings, Station, load_settings
from smog.features import build_table, check_no_leakage
from smog.models import effect_per_100_fires, leave_one_winter_out, model_specs, score_table

RAW = ROOT / "data" / "raw"
INTERIM = ROOT / "data" / "interim"
RESULTS = ROOT / "experiments" / "results"
PM25_EXPORT = RAW / "pm25_hourly_sentinel_export.csv"


def _span(s: Settings, winters: list[int]) -> tuple[date, date]:
    # Start 3 days early so the first winter day already has its fire lags.
    return date(min(winters), 9, 27), date(max(winters) + 1, 2, 28)


def cmd_data(s: Settings) -> int:
    RAW.mkdir(parents=True, exist_ok=True)
    winters = s.headline_winters + s.second_station_winters
    start, end = _span(s, winters)
    end = min(end, date.today())

    for st, tag in ((s.station, "station"), (s.second_station, "second_station")):
        out = RAW / f"weather_hourly_{tag}.parquet"
        if not out.exists():
            print(f"weather: downloading {start}..{end} for {st.name}")
            w = weather.fetch_hourly(
                st.latitude, st.longitude, start, end, s.weather_variables, s.timezone
            )
            weather.validate_hourly(w, s.weather_variables).to_parquet(out, index=False)
            manifest.record(
                out, weather.ARCHIVE_URL, str(start), str(end), len(w), "CC BY 4.0 (Open-Meteo)"
            )

    key = os.environ.get("FIRMS_MAP_KEY", "").strip()
    if not key:
        print("fires: FIRMS_MAP_KEY is not set in .env, skipping (see .env.example)")
    for src in s.fire_sources if key else []:
        out = RAW / f"firms_{src}.parquet"
        if not out.exists():
            print(f"fires: downloading {src} {start}..{end} ({fires.MAX_DAYS} days per request)")
            f = fires.fetch_area(key, src, s.fire_bbox, start, end)
            fires.validate(f).to_parquet(out, index=False)
            manifest.record(
                out,
                fires.AREA_URL.replace("{key}", "<MAP_KEY>"),
                str(start),
                str(end),
                len(f),
                "NASA FIRMS, open data (cite LANCE FIRMS)",
            )

    if PM25_EXPORT.exists():
        h = pm25.load_export(PM25_EXPORT)
        manifest.record(
            PM25_EXPORT,
            "sentinel-aq export (complete/revised location-days)",
            str(h["hour_local"].min().date()),
            str(h["hour_local"].max().date()),
            len(h),
            "OpenAQ: 8664 licence not stated; 4568423 CC BY 4.0; not redistributed",
        )
    else:
        print(
            f"pm25: export not found at {PM25_EXPORT.relative_to(ROOT)}; run scripts/export_pm25.sh"
        )

    bad = manifest.verify()
    print("manifest: OK" if not bad else f"manifest: mismatched {bad}")
    return 0 if not bad else 1


def _station_table(
    s: Settings, st: Station, tag: str, winters: list[int], rings: list[float], tol: float
) -> pd.DataFrame:
    w = weather.daily(pd.read_parquet(RAW / f"weather_hourly_{tag}.parquet"))
    raw_f = pd.concat([pd.read_parquet(RAW / f"firms_{src}.parquet") for src in s.fire_sources])
    f = fires.prepare(raw_f, s.keep_confidence, s.timezone)
    wind = w.set_index("date")[f"wind_from_{s.upwind_wind_level}"]
    fd = fires.daily_features(f, wind, st.latitude, st.longitude, rings, tol)
    pm = pm25.daily_means(pm25.load_export(PM25_EXPORT), s.min_valid_hours)
    pm = pm[pm["location_id"] == st.id]
    t = build_table(pm, w, fd, s.lags_days, s.winter_months)
    t = t[t["winter"].isin(winters)].reset_index(drop=True)
    for col in [c for c in fd.columns if c.startswith("fires_up_")][:1]:
        for lag in s.lags_days:
            check_no_leakage(t, fd, col, lag)
    return t


def _evaluate(
    s: Settings, t: pd.DataFrame, fire_kind: str = "up", lags: tuple[int, ...] = (0, 1, 2, 3)
) -> pd.DataFrame:
    specs = model_specs(t, fire_kind, lags)
    preds = leave_one_winter_out(t, specs)
    return score_table(preds, specs, s.bootstrap_block_days, s.bootstrap_reps, s.random_seed)


def _lag_figure(eff: pd.DataFrame, placebo: pd.DataFrame, out: Path) -> None:
    # Imported here so `smog data` does not load matplotlib.
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(6.5, 4))
    for df, label, dx in (
        (eff, "Upwind fires", -0.08),
        (placebo, "Downwind fires (placebo)", 0.08),
    ):
        ax.errorbar(
            df["lag_days"] + dx,
            df["effect_per_100_fires"],
            yerr=[
                df["effect_per_100_fires"] - df["ci_lo"],
                df["ci_hi"] - df["effect_per_100_fires"],
            ],
            fmt="o",
            capsize=4,
            label=label,
        )
    ax.axhline(0, color="grey", lw=0.8)
    ax.set_xticks([0, 1, 2, 3])
    ax.set_xlabel("Lag (days before the PM2.5 day)")
    ax.set_ylabel("Change in daily PM2.5 (µg/m³)\nper 100 more fires, 95% CI")
    ax.set_title("Lahore winter PM2.5 and fires 0-500 km away, after weather")
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(out, dpi=200)
    plt.close(fig)


def cmd_results(s: Settings) -> int:
    missing = [
        p.name
        for p in (PM25_EXPORT, *[RAW / f"firms_{x}.parquet" for x in s.fire_sources])
        if not p.exists()
    ]
    if missing:
        print(f"results: missing inputs {missing}; run `make data` first")
        return 1
    RESULTS.mkdir(parents=True, exist_ok=True)
    t = _station_table(
        s, s.station, "station", s.headline_winters, s.rings_km, s.upwind_tolerance_deg
    )
    t.to_csv(RESULTS / "table_headline_station.csv", index=False)

    _evaluate(s, t).to_csv(RESULTS / "scores_headline.csv", index=False)
    _evaluate(s, t, "down").to_csv(RESULTS / "scores_placebo_downwind.csv", index=False)

    eff = effect_per_100_fires(t, "up")
    placebo = effect_per_100_fires(t, "down")
    eff.to_csv(RESULTS / "effect_by_lag.csv", index=False)
    placebo.to_csv(RESULTS / "effect_by_lag_placebo.csv", index=False)
    by_month = []
    for label, months in (
        ("Oct-Dec", s.burning_months),
        ("Jan-Feb", [m for m in s.winter_months if m not in s.burning_months]),
    ):
        e = effect_per_100_fires(t, "up", months)
        e.insert(0, "months", label)
        by_month.append(e)
    pd.concat(by_month).to_csv(RESULTS / "effect_by_lag_and_month.csv", index=False)
    _lag_figure(eff, placebo, RESULTS / "fig_effect_by_lag.png")

    # Robustness: exclude each Diwali and the day after (night fireworks raise the next day's mean).
    hol = pd.read_csv(ROOT / "config" / "holidays.csv", parse_dates=["date"])
    excluded = set(hol["date"]) | set(hol["date"] + pd.Timedelta(days=1))
    e = effect_per_100_fires(t[~t["date"].isin(excluded)], "up")
    e.insert(0, "days_excluded", int(t["date"].isin(excluded).sum()))
    e.to_csv(RESULTS / "robustness_without_diwali.csv", index=False)

    rob = []
    for rings in [s.rings_km, *s.rings_alternatives]:
        for tol in [s.upwind_tolerance_deg, *s.tolerance_alternatives]:
            tt = _station_table(s, s.station, "station", s.headline_winters, rings, tol)
            e = effect_per_100_fires(tt, "up")
            e.insert(0, "tolerance_deg", tol)
            e.insert(0, "rings_km", "-".join(str(int(r)) for r in rings))
            rob.append(e)
    pd.concat(rob).to_csv(RESULTS / "robustness_rings_tolerance.csv", index=False)

    if (RAW / "weather_hourly_second_station.parquet").exists():
        t2 = _station_table(
            s,
            s.second_station,
            "second_station",
            s.second_station_winters,
            s.rings_km,
            s.upwind_tolerance_deg,
        )
        if len(t2) > 30:
            effect_per_100_fires(t2, "up").to_csv(
                RESULTS / "effect_by_lag_model_town.csv", index=False
            )
    print(f"results: written to {RESULTS.relative_to(ROOT)}")
    return 0


def cmd_posthoc(s: Settings) -> int:
    """Checks added after the first results were seen (decisions D13-D16). Labelled post-hoc."""
    table = RESULTS / "table_headline_station.csv"
    if not table.exists():
        print("posthoc: run `make results` first")
        return 1
    t = pd.read_csv(table, parse_dates=["date"])
    fire = [c for c in t.columns if c.startswith("fires_")]
    rows = []

    def add(check: str, scores: pd.DataFrame) -> None:
        scores.insert(0, "check", check)
        rows.append(scores)

    # D13: log(1 + count) so a few extreme fire days (early Nov 2019) do not dominate.
    t_log = t.copy()
    t_log[fire] = np.log1p(t_log[fire])
    add("log1p_fire_counts", _evaluate(s, t_log))
    # D14: leave winter 2019 out entirely.
    t_no19 = t[t["winter"] != 2019].reset_index(drop=True)
    add("without_winter_2019", _evaluate(s, t_no19))
    # D15: forecast setting, fires from 1-3 days before only (same-day fires are not known ahead).
    add("lags_1_to_3_only", _evaluate(s, t, "up", (1, 2, 3)))
    pd.concat(rows).to_csv(RESULTS / "posthoc_scores.csv", index=False)

    e = effect_per_100_fires(t_no19, "up")
    e.insert(0, "check", "without_winter_2019")
    e.to_csv(RESULTS / "posthoc_effect_without_2019.csv", index=False)

    # D16 (diagnostic): drop only 6-9 Nov 2019, the days that carry the 6 Nov fire count
    # (5,663 upwind detections, then rain) at lags 0-3.
    one_event = (t["date"] >= "2019-11-06") & (t["date"] <= "2019-11-09")
    e = effect_per_100_fires(t[~one_event], "up")
    e.insert(0, "check", "without_2019-11-06_to_09")
    e.to_csv(RESULTS / "posthoc_effect_without_6_to_9_nov_2019.csv", index=False)
    print(f"posthoc: written to {RESULTS.relative_to(ROOT)}")
    return 0


def main(argv: list[str] | None = None) -> int:
    load_dotenv(ROOT / ".env")
    load_dotenv(ROOT.parent / ".env")
    ap = argparse.ArgumentParser(prog="smog")
    ap.add_argument("command", choices=["data", "results", "posthoc"])
    args = ap.parse_args(argv)
    s = load_settings()
    return {"data": cmd_data, "results": cmd_results, "posthoc": cmd_posthoc}[args.command](s)


if __name__ == "__main__":
    sys.exit(main())
