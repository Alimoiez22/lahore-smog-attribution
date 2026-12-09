"""Baselines, fire models, leave-one-winter-out evaluation, block bootstrap and effect size."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
import statsmodels.api as sm
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import LinearRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from smog.features import CALENDAR_COLS, WEATHER_COLS


def fire_cols(
    table: pd.DataFrame, kind: str = "up", lags: tuple[int, ...] = (0, 1, 2, 3)
) -> list[str]:
    """Fire-count columns of one kind ('up', 'down', 'all') for the given lags (0 = same day)."""
    cols = []
    for c in table.columns:
        if not c.startswith(f"fires_{kind}_"):
            continue
        lag = int(c.rsplit("_lag", 1)[1]) if "_lag" in c else 0
        if lag in lags:
            cols.append(c)
    return sorted(cols)


def _climatology_predict(train: pd.DataFrame, test: pd.DataFrame) -> np.ndarray:
    by_month = train.groupby("month")["pm25"].mean()
    return test["month"].map(by_month).fillna(train["pm25"].mean()).to_numpy()


def _make(kind: str):  # noqa: ANN202 - returns an sklearn estimator
    if kind == "linear":
        return make_pipeline(StandardScaler(), LinearRegression())
    if kind == "gbm":
        return HistGradientBoostingRegressor(
            max_iter=300, learning_rate=0.05, max_leaf_nodes=15, min_samples_leaf=20, random_state=0
        )
    raise ValueError(kind)


@dataclass(frozen=True)
class Spec:
    name: str
    kind: str  # climatology | linear | gbm
    features: list[str]


def model_specs(
    table: pd.DataFrame, fire_kind: str = "up", lags: tuple[int, ...] = (0, 1, 2, 3)
) -> list[Spec]:
    weather = WEATHER_COLS + CALENDAR_COLS
    fires = fire_cols(table, fire_kind, lags)
    return [
        Spec("B1_climatology", "climatology", []),
        Spec("B2_weather_linear", "linear", weather),
        Spec("B3_weather_gbm", "gbm", weather),
        Spec("F2_fire_linear", "linear", weather + fires),
        Spec("F3_fire_gbm", "gbm", weather + fires),
    ]


TWINS = {"F2_fire_linear": "B2_weather_linear", "F3_fire_gbm": "B3_weather_gbm"}


def leave_one_winter_out(table: pd.DataFrame, specs: list[Spec]) -> pd.DataFrame:
    """Out-of-fold predictions: each winter is predicted by models trained on the other winters.
    Rows with any missing feature (e.g. the first days, which have no lag yet) are dropped once,
    up front, so every model is scored on exactly the same days."""
    needed = sorted({f for s in specs for f in s.features})
    data = table.dropna(subset=[*needed, "pm25"]).reset_index(drop=True)
    preds = data[["date", "winter", "month", "pm25"]].copy()
    for s in specs:
        preds[s.name] = np.nan
        for w in sorted(data["winter"].unique()):
            tr, te = data["winter"] != w, data["winter"] == w
            if s.kind == "climatology":
                p = _climatology_predict(data[tr], data[te])
            else:
                m = _make(s.kind).fit(data.loc[tr, s.features], data.loc[tr, "pm25"])
                p = m.predict(data.loc[te, s.features])
            preds.loc[te, s.name] = p
    return preds


def metrics(y: np.ndarray, p: np.ndarray) -> dict[str, float]:
    err = y - p
    ss_res = float(np.sum(err**2))
    ss_tot = float(np.sum((y - y.mean()) ** 2))
    return {
        "mae": float(np.mean(np.abs(err))),
        "rmse": float(np.sqrt(np.mean(err**2))),
        "r2": 1 - ss_res / ss_tot if ss_tot > 0 else float("nan"),
    }


def block_indices(n: int, block: int, rng: np.random.Generator) -> np.ndarray:
    """Moving-block bootstrap: draw random blocks of `block` consecutive rows until n rows."""
    starts = rng.integers(0, max(n - block + 1, 1), size=int(np.ceil(n / block)))
    idx = np.concatenate([np.arange(s, min(s + block, n)) for s in starts])
    return idx[:n]


def score_table(
    preds: pd.DataFrame, specs: list[Spec], block: int, reps: int, seed: int
) -> pd.DataFrame:
    """MAE/RMSE/R² per model, plus MAE improvement of each fire model over its weather-only twin
    with a 95% moving-block bootstrap interval (positive improvement = fire model is better)."""
    y = preds["pm25"].to_numpy()
    rows = [{"model": s.name, **metrics(y, preds[s.name].to_numpy())} for s in specs]
    out = pd.DataFrame(rows).set_index("model")
    rng = np.random.default_rng(seed)
    p = preds.sort_values("date").reset_index(drop=True)
    yy = p["pm25"].to_numpy()
    draws = [block_indices(len(p), block, rng) for _ in range(reps)]
    for fire, twin in TWINS.items():
        if fire not in out.index:
            continue
        e_f, e_t = np.abs(yy - p[fire].to_numpy()), np.abs(yy - p[twin].to_numpy())
        point = float(np.mean(e_t - e_f))
        boot = np.array([np.mean(e_t[i] - e_f[i]) for i in draws])
        out.loc[fire, "mae_improvement"] = point
        out.loc[fire, "mae_improvement_lo"] = float(np.percentile(boot, 2.5))
        out.loc[fire, "mae_improvement_hi"] = float(np.percentile(boot, 97.5))
    return out.reset_index()


def effect_per_100_fires(
    table: pd.DataFrame, fire_kind: str = "up", months: list[int] | None = None, max_lag: int = 3
) -> pd.DataFrame:
    """OLS of PM2.5 on weather + calendar + total fire count (all rings) at each lag 0..max_lag.
    Reports the change in PM2.5 (µg/m³) per 100 additional fires, with Newey-West (HAC, 7-day)
    standard errors because the residuals are autocorrelated."""
    d = table if months is None else table[table["month"].isin(months)]
    totals = {}
    for lag in range(max_lag + 1):
        cols = fire_cols(d, fire_kind, (lag,))
        totals[f"fires_{fire_kind}_total_lag{lag}"] = (
            d[cols].sum(axis=1, min_count=len(cols)) / 100.0
        )
    x = pd.concat([d[WEATHER_COLS + CALENDAR_COLS], pd.DataFrame(totals, index=d.index)], axis=1)
    data = pd.concat([d["pm25"], x], axis=1).dropna()
    res = sm.OLS(data["pm25"], sm.add_constant(data.drop(columns="pm25"))).fit(
        cov_type="HAC", cov_kwds={"maxlags": 7}
    )
    ci = res.conf_int(alpha=0.05)
    rows = []
    for lag, name in enumerate(totals):
        rows.append(
            {
                "lag_days": lag,
                "effect_per_100_fires": float(res.params[name]),
                "ci_lo": float(ci.loc[name, 0]),
                "ci_hi": float(ci.loc[name, 1]),
                "p_value": float(res.pvalues[name]),
                "n_days": int(res.nobs),
            }
        )
    return pd.DataFrame(rows)
