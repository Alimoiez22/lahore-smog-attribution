"""Hourly PM2.5 from the sentinel-aq export -> daily means with a minimum-hours rule.

Expected export columns (one row per location-hour, already restricted by sentinel-aq to
location-days marked complete or revised): location_id, hour_local (ISO timestamp in PKT),
pm25 (µg/m³).
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

REQUIRED = {"location_id", "hour_local", "pm25"}


def validate_hourly(df: pd.DataFrame) -> pd.DataFrame:
    """Data contract for the hourly export. Raises ValueError with the first broken rule."""
    missing = REQUIRED - set(df.columns)
    if missing:
        raise ValueError(f"PM2.5 export is missing columns: {sorted(missing)}")
    out = df.copy()
    out["hour_local"] = pd.to_datetime(out["hour_local"])
    out["pm25"] = pd.to_numeric(out["pm25"], errors="raise")
    if out.duplicated(["location_id", "hour_local"]).any():
        raise ValueError("PM2.5 export has duplicate location-hours")
    if (out["pm25"] < 0).any():
        raise ValueError("PM2.5 export has negative concentrations")
    if (out["hour_local"].dt.minute != 0).any():
        raise ValueError("PM2.5 export timestamps must be on the hour")
    return out


def daily_means(hourly: pd.DataFrame, min_valid_hours: int) -> pd.DataFrame:
    """Daily mean per location, kept only when the day has at least `min_valid_hours` hours."""
    h = validate_hourly(hourly).dropna(subset=["pm25"])
    h["date"] = h["hour_local"].dt.normalize()
    g = h.groupby(["location_id", "date"])["pm25"].agg(pm25="mean", n_hours="count").reset_index()
    return g[g["n_hours"] >= min_valid_hours].reset_index(drop=True)


def load_export(path: Path) -> pd.DataFrame:
    return validate_hourly(pd.read_csv(path))
