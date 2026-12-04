"""NASA FIRMS VIIRS active fires -> daily upwind/downwind counts and FRP per ring.

FIRMS area API: /api/area/csv/{MAP_KEY}/{SOURCE}/{west,south,east,north}/{DAY_RANGE}/{DATE}
returns up to DAY_RANGE (1..5, the limit as of Dec 2026) days starting at DATE. Times are UTC.
"""

from __future__ import annotations

import time
from datetime import date, timedelta
from io import StringIO

import numpy as np
import pandas as pd
import requests

from smog.geo import bearing_deg, haversine_km, is_downwind, is_upwind, ring_index

AREA_URL = "https://firms.modaps.eosdis.nasa.gov/api/area/csv/{key}/{source}/{bbox}/{days}/{start}"
MAX_DAYS = 5
RETRIES = 5


def _get_with_retries(url: str) -> requests.Response:
    """GET with backoff on network errors and 5xx; a 4xx (bad request) fails at once."""
    for attempt in range(RETRIES):
        try:
            resp = requests.get(url, timeout=180)
            if resp.status_code < 500:
                resp.raise_for_status()
                return resp
            if attempt == RETRIES - 1:
                resp.raise_for_status()
        except (requests.ConnectionError, requests.Timeout):
            if attempt == RETRIES - 1:
                raise
        time.sleep(2**attempt * 5)
    raise RuntimeError("unreachable")


def fetch_area(key: str, source: str, bbox: list[float], start: date, end: date) -> pd.DataFrame:
    """Download all detections for `source` in `bbox` between start and end (inclusive)."""
    frames = []
    box = ",".join(f"{v:g}" for v in bbox)
    cur = start
    while cur <= end:
        days = min(MAX_DAYS, (end - cur).days + 1)
        url = AREA_URL.format(key=key, source=source, bbox=box, days=days, start=cur.isoformat())
        resp = _get_with_retries(url)
        if resp.text.startswith("Invalid") or "error" in resp.text[:200].lower():
            raise RuntimeError(f"FIRMS refused the request for {source} {cur}: {resp.text[:120]}")
        if resp.text.strip():
            frames.append(pd.read_csv(StringIO(resp.text)))
        cur += timedelta(days=days)
        time.sleep(0.5)  # stay well under the FIRMS rate limit
    if not frames:
        return pd.DataFrame()
    df = pd.concat(frames, ignore_index=True)
    df["source"] = source
    return df


def validate(df: pd.DataFrame) -> pd.DataFrame:
    """Data contract for raw FIRMS VIIRS rows."""
    need = {"latitude", "longitude", "acq_date", "acq_time", "confidence", "frp"}
    missing = need - set(df.columns)
    if missing:
        raise ValueError(f"FIRMS data is missing columns: {sorted(missing)}")
    if not df["latitude"].between(-90, 90).all() or not df["longitude"].between(-180, 180).all():
        raise ValueError("FIRMS coordinates out of range")
    if (df["frp"] < 0).any():
        raise ValueError("negative fire radiative power")
    if not set(df["confidence"].astype(str).str.lower()) <= {
        "l",
        "n",
        "h",
        "low",
        "nominal",
        "high",
    }:
        raise ValueError(f"unexpected VIIRS confidence values: {sorted(set(df['confidence']))}")
    return df


def prepare(raw: pd.DataFrame, keep_confidence: list[str], timezone: str) -> pd.DataFrame:
    """Filter by confidence and add the local (PKT) date.

    Counts are detections from both satellites, not unique fires: one fire seen by S-NPP and
    NOAA-20 counts twice. That is consistent across days, so it scales the effect size but does
    not bias the comparison between days (decision D10).
    """
    df = validate(raw).copy()
    conf = df["confidence"].astype(str).str.lower().str[0]
    df = df[conf.isin(keep_confidence)]
    hhmm = df["acq_time"].astype(int).astype(str).str.zfill(4)
    utc = pd.to_datetime(df["acq_date"] + " " + hhmm, format="%Y-%m-%d %H%M", utc=True)
    df["date"] = utc.dt.tz_convert(timezone).dt.tz_localize(None).dt.normalize()
    if "source" not in df:
        df["source"] = "unknown"
    return df[["date", "latitude", "longitude", "frp", "source"]].reset_index(drop=True)


def daily_features(
    fires: pd.DataFrame,
    wind_from: pd.Series,
    lat: float,
    lon: float,
    rings_km: list[float],
    tolerance: float,
) -> pd.DataFrame:
    """Per day and ring: upwind/downwind/all fire counts and FRP sums.

    `wind_from` is indexed by date (that day's mean wind FROM direction). A fire on day d is
    tested against day d's wind; lags are added later, so no future information is used here.
    """
    f = fires.copy()
    f["dist_km"] = haversine_km(lat, lon, f["latitude"], f["longitude"])
    f["bearing"] = bearing_deg(lat, lon, f["latitude"], f["longitude"])
    f["ring"] = ring_index(f["dist_km"], rings_km)
    f = f[f["ring"] >= 0]
    f["wind_from"] = f["date"].map(wind_from)
    f = f.dropna(subset=["wind_from"])
    f["up"] = is_upwind(f["bearing"], f["wind_from"], tolerance)
    f["down"] = is_downwind(f["bearing"], f["wind_from"], tolerance)

    out = pd.DataFrame(index=pd.DatetimeIndex(sorted(wind_from.index), name="date"))
    for r in range(len(rings_km) - 1):
        label = f"r{int(rings_km[r])}_{int(rings_km[r + 1])}"
        fr = f[f["ring"] == r]
        for kind, mask in (("up", fr["up"]), ("down", fr["down"]), ("all", np.ones(len(fr), bool))):
            sel = fr[np.asarray(mask)]
            g = sel.groupby("date")
            out[f"fires_{kind}_{label}"] = g.size().reindex(out.index, fill_value=0)
            out[f"frp_{kind}_{label}"] = g["frp"].sum().reindex(out.index, fill_value=0.0)
    return out.reset_index()
