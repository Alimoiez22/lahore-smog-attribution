"""Distances, bearings and the upwind test.

Convention: a bearing is measured clockwise from true north, in degrees [0, 360).
Meteorological wind direction is the direction the wind blows FROM. A fire is upwind
of the station when the bearing from the station to the fire is close to the wind's
"from" direction, because then the wind carries air from the fire toward the station.
"""

from __future__ import annotations

import numpy as np
import numpy.typing as npt

EARTH_RADIUS_KM = 6371.0088

FloatArray = npt.NDArray[np.float64]


def haversine_km(lat1: float, lon1: float, lat2: npt.ArrayLike, lon2: npt.ArrayLike) -> FloatArray:
    """Great-circle distance in km from one point to one or many points."""
    p1, l1 = np.radians(lat1), np.radians(lon1)
    p2, l2 = np.radians(np.asarray(lat2, dtype=float)), np.radians(np.asarray(lon2, dtype=float))
    a = np.sin((p2 - p1) / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin((l2 - l1) / 2) ** 2
    return np.asarray(2 * EARTH_RADIUS_KM * np.arcsin(np.sqrt(a)), dtype=float)


def bearing_deg(lat1: float, lon1: float, lat2: npt.ArrayLike, lon2: npt.ArrayLike) -> FloatArray:
    """Initial bearing from point 1 to point(s) 2, degrees clockwise from north, [0, 360)."""
    p1, l1 = np.radians(lat1), np.radians(lon1)
    p2, l2 = np.radians(np.asarray(lat2, dtype=float)), np.radians(np.asarray(lon2, dtype=float))
    x = np.sin(l2 - l1) * np.cos(p2)
    y = np.cos(p1) * np.sin(p2) - np.sin(p1) * np.cos(p2) * np.cos(l2 - l1)
    return np.asarray((np.degrees(np.arctan2(x, y)) + 360.0) % 360.0, dtype=float)


def angle_diff_deg(a: npt.ArrayLike, b: npt.ArrayLike) -> FloatArray:
    """Smallest absolute difference between two angles, in [0, 180]."""
    d = np.abs((np.asarray(a, dtype=float) - np.asarray(b, dtype=float)) % 360.0)
    return np.asarray(np.minimum(d, 360.0 - d), dtype=float)


def is_upwind(
    fire_bearing: npt.ArrayLike, wind_from: npt.ArrayLike, tolerance: float
) -> npt.NDArray[np.bool_]:
    """True where the fire lies within `tolerance` degrees of the wind's FROM direction."""
    return np.asarray(angle_diff_deg(fire_bearing, wind_from) <= tolerance)


def is_downwind(
    fire_bearing: npt.ArrayLike, wind_from: npt.ArrayLike, tolerance: float
) -> npt.NDArray[np.bool_]:
    """True where the fire lies within `tolerance` of the direction the wind blows TO (placebo)."""
    return is_upwind(fire_bearing, (np.asarray(wind_from, dtype=float) + 180.0) % 360.0, tolerance)


def ring_index(distance_km: npt.ArrayLike, edges_km: list[float]) -> npt.NDArray[np.int64]:
    """Ring number for each distance: 0 for [e0, e1), 1 for [e1, e2), ...; -1 outside all rings."""
    d = np.asarray(distance_km, dtype=float)
    idx = np.searchsorted(np.asarray(edges_km, dtype=float), d, side="right") - 1
    idx[(d < edges_km[0]) | (d >= edges_km[-1])] = -1
    return np.asarray(idx, dtype=np.int64)


def vector_mean_direction(
    direction_deg: npt.ArrayLike, speed: npt.ArrayLike | None = None
) -> float:
    """Mean of wind directions as unit (or speed-weighted) vectors, in [0, 360).

    A plain average of 350 and 10 gives 180, which is wrong; the vector mean gives 0.
    Returns NaN when the vectors cancel out exactly or when there is no valid input.
    """
    d = np.radians(np.asarray(direction_deg, dtype=float))
    w = np.ones_like(d) if speed is None else np.asarray(speed, dtype=float)
    ok = ~(np.isnan(d) | np.isnan(w))
    if not ok.any():
        return float("nan")
    u = float(np.sum(w[ok] * np.sin(d[ok])))
    v = float(np.sum(w[ok] * np.cos(d[ok])))
    if np.hypot(u, v) < 1e-9:
        return float("nan")
    return float((np.degrees(np.arctan2(u, v)) + 360.0) % 360.0)
