"""Open-Meteo historical weather (ERA5) for the station, hourly -> daily."""

from __future__ import annotations

from datetime import date

import numpy as np
import pandas as pd
import requests

from smog.geo import vector_mean_direction

ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"


def fetch_hourly(
    lat: float, lon: float, start: date, end: date, variables: list[str], timezone: str
) -> pd.DataFrame:
    """Download hourly ERA5 variables for one point. Times are local (`timezone`)."""
    params: dict[str, str | float] = {
        "latitude": lat,
        "longitude": lon,
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
        "hourly": ",".join(variables),
        "timezone": timezone,
        "models": "era5",
    }
    resp = requests.get(ARCHIVE_URL, params=params, timeout=120)
    resp.raise_for_status()
    hourly = resp.json()["hourly"]
    df = pd.DataFrame(hourly).rename(columns={"time": "hour_local"})
    df["hour_local"] = pd.to_datetime(df["hour_local"])
    return df


def validate_hourly(df: pd.DataFrame, variables: list[str]) -> pd.DataFrame:
    """Data contract for hourly weather."""
    missing = {"hour_local", *variables} - set(df.columns)
    if missing:
        raise ValueError(f"weather is missing columns: {sorted(missing)}")
    if df["hour_local"].duplicated().any():
        raise ValueError("weather has duplicate hours")
    for col in [c for c in variables if c.startswith("wind_direction")]:
        bad = df[col].dropna()
        if ((bad < 0) | (bad > 360)).any():
            raise ValueError(f"{col} outside 0..360")
    if (
        "relative_humidity_2m" in df
        and ((df["relative_humidity_2m"] < 0) | (df["relative_humidity_2m"] > 100)).any()
    ):
        raise ValueError("relative humidity outside 0..100")
    if "precipitation" in df and (df["precipitation"] < 0).any():
        raise ValueError("negative precipitation")
    return df


def daily(hourly: pd.DataFrame) -> pd.DataFrame:
    """Daily features. Wind direction is a speed-weighted vector mean (never a plain mean)."""
    h = hourly.copy()
    h["date"] = h["hour_local"].dt.normalize()
    rows = []
    for d, g in h.groupby("date"):
        row: dict[str, float | pd.Timestamp] = {"date": pd.Timestamp(str(d))}
        for lvl in ("10m", "100m"):
            spd, wdir = g[f"wind_speed_{lvl}"], g[f"wind_direction_{lvl}"]
            row[f"wind_speed_{lvl}"] = float(spd.mean())
            mean_dir = vector_mean_direction(wdir, spd)
            row[f"wind_from_{lvl}"] = mean_dir
            row[f"wind_from_{lvl}_sin"] = float(np.sin(np.radians(mean_dir)))
            row[f"wind_from_{lvl}_cos"] = float(np.cos(np.radians(mean_dir)))
        row["temperature"] = float(g["temperature_2m"].mean())
        row["rel_humidity"] = float(g["relative_humidity_2m"].mean())
        row["precipitation"] = float(g["precipitation"].sum())
        row["blh_mean"] = float(g["boundary_layer_height"].mean())
        row["blh_min"] = float(g["boundary_layer_height"].min())
        row["n_hours"] = float(g["temperature_2m"].notna().sum())
        rows.append(row)
    return pd.DataFrame(rows)
