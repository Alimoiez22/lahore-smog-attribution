"""Join PM2.5, weather and fires into one daily table; add lags and calendar features."""

from __future__ import annotations

import numpy as np
import pandas as pd

from smog.config import winter_of

WEATHER_COLS = [
    "wind_speed_10m",
    "wind_speed_100m",
    "wind_from_100m_sin",
    "wind_from_100m_cos",
    "temperature",
    "rel_humidity",
    "precipitation",
    "blh_mean",
    "blh_min",
]
CALENDAR_COLS = ["doy_sin", "doy_cos", "weekday"]


def add_lags(df: pd.DataFrame, cols: list[str], lags: list[int]) -> pd.DataFrame:
    """Add `col_lagK` = value K calendar days earlier. Uses the date, not row order, so gaps
    in the table can never shift a value onto the wrong day."""
    out = df.set_index("date").sort_index()
    full = out.reindex(pd.date_range(out.index.min(), out.index.max(), freq="D"))
    for c in cols:
        for k in lags:
            out[f"{c}_lag{k}"] = full[c].shift(k).reindex(out.index)
    return out.reset_index().rename(columns={"index": "date"})


def add_calendar(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    doy = out["date"].dt.day_of_year
    out["doy_sin"] = np.sin(2 * np.pi * doy / 365.25)
    out["doy_cos"] = np.cos(2 * np.pi * doy / 365.25)
    out["weekday"] = out["date"].dt.day_of_week
    out["month"] = out["date"].dt.month
    out["winter"] = [winter_of(d.month, d.year) for d in out["date"]]
    return out


def build_table(
    pm: pd.DataFrame,
    weather: pd.DataFrame,
    fire_daily: pd.DataFrame,
    lags: list[int],
    winter_months: list[int],
) -> pd.DataFrame:
    """Daily modelling table for one station. Lags are computed on the full calendar first,
    then rows are restricted to winter days that have PM2.5."""
    fire_cols = [c for c in fire_daily.columns if c.startswith(("fires_", "frp_"))]
    base = weather.merge(fire_daily, on="date", how="left")
    base[fire_cols] = base[fire_cols].fillna(0)
    base = add_lags(base, fire_cols, lags)
    base = add_calendar(base)
    table = pm[["date", "pm25"]].merge(base, on="date", how="inner")
    return table[table["month"].isin(winter_months)].reset_index(drop=True)


def check_no_leakage(table: pd.DataFrame, source: pd.DataFrame, col: str, lag: int) -> None:
    """Every `col_lag{lag}` value must equal `col` exactly `lag` days earlier in `source`.
    Raises AssertionError on the first mismatch (used by the test suite and by `make results`)."""
    src = source.set_index("date")[col]
    for d, v in zip(table["date"], table[f"{col}_lag{lag}"], strict=True):
        prev = d - pd.Timedelta(days=lag)
        expected = src.get(prev, np.nan)
        if not (np.isnan(v) and np.isnan(expected)) and v != expected:
            raise AssertionError(f"{col}_lag{lag} on {d.date()} uses data not from {prev.date()}")
