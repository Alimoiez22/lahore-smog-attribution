"""Load config/settings.yaml into a typed, validated object."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class Station:
    id: int
    name: str
    latitude: float
    longitude: float


@dataclass(frozen=True)
class Settings:
    station: Station
    second_station: Station
    timezone: str
    winter_months: list[int]
    burning_months: list[int]
    headline_winters: list[int]
    second_station_winters: list[int]
    min_valid_hours: int
    fire_bbox: list[float]
    fire_sources: list[str]
    keep_confidence: list[str]
    rings_km: list[float]
    upwind_tolerance_deg: float
    lags_days: list[int]
    upwind_wind_level: str
    weather_variables: list[str]
    bootstrap_block_days: int
    bootstrap_reps: int
    random_seed: int
    rings_alternatives: list[list[float]]
    tolerance_alternatives: list[float]


def _check(cond: bool, msg: str) -> None:
    if not cond:
        raise ValueError(f"config/settings.yaml: {msg}")


def load_settings(path: Path | None = None) -> Settings:
    raw: dict[str, Any] = yaml.safe_load((path or ROOT / "config" / "settings.yaml").read_text())
    f, w, e, r = raw["fires"], raw["weather"], raw["evaluation"], raw["robustness"]
    s = Settings(
        station=Station(**raw["station"]),
        second_station=Station(**raw["second_station"]),
        timezone=raw["timezone"],
        winter_months=list(raw["winter_months"]),
        burning_months=list(raw["burning_months"]),
        headline_winters=list(raw["headline_winters"]),
        second_station_winters=list(raw["second_station_winters"]),
        min_valid_hours=int(raw["pm25"]["min_valid_hours"]),
        fire_bbox=[float(x) for x in f["bbox"]],
        fire_sources=list(f["sources"]),
        keep_confidence=list(f["keep_confidence"]),
        rings_km=[float(x) for x in f["rings_km"]],
        upwind_tolerance_deg=float(f["upwind_tolerance_deg"]),
        lags_days=list(f["lags_days"]),
        upwind_wind_level=str(w["upwind_wind_level"]),
        weather_variables=list(w["hourly_variables"]),
        bootstrap_block_days=int(e["bootstrap_block_days"]),
        bootstrap_reps=int(e["bootstrap_reps"]),
        random_seed=int(e["random_seed"]),
        rings_alternatives=[[float(x) for x in ring] for ring in r["rings_km_alternatives"]],
        tolerance_alternatives=[float(x) for x in r["tolerance_alternatives"]],
    )
    _check(0 < s.min_valid_hours <= 24, "min_valid_hours must be in 1..24")
    _check(s.rings_km == sorted(s.rings_km) and len(s.rings_km) >= 2, "rings_km must be ascending")
    _check(0 < s.upwind_tolerance_deg <= 90, "upwind_tolerance_deg must be in (0, 90]")
    _check(all(lag >= 1 for lag in s.lags_days), "lags must be >= 1 day")
    _check(set(s.burning_months) <= set(s.winter_months), "burning_months must be winter months")
    _check(s.upwind_wind_level in {"10m", "100m"}, "upwind_wind_level must be 10m or 100m")
    return s


def winter_of(month: int, year: int) -> int:
    """Winter label = the year the winter starts (Jan-Feb belong to the previous year's winter)."""
    return year if month >= 7 else year - 1
