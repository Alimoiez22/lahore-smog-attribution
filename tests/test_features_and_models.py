import numpy as np
import pandas as pd
import pytest

from smog.features import CALENDAR_COLS, WEATHER_COLS, add_lags, build_table, check_no_leakage
from smog.fires import daily_features
from smog.models import (
    block_indices,
    effect_per_100_fires,
    leave_one_winter_out,
    metrics,
    model_specs,
    score_table,
)

LAT, LON = 31.560078, 74.33589
WINTER = [10, 11, 12, 1, 2]


def test_daily_fire_features_split_upwind_downwind_and_rings():
    day = pd.Timestamp("2023-11-01")
    # Two fires ~50 km east, one ~300 km east, one ~50 km west. Wind blows FROM the east (90°).
    f = pd.DataFrame(
        {
            "date": [day] * 4,
            "latitude": [LAT, LAT, LAT, LAT],
            "longitude": [LON + 0.53, LON + 0.53, LON + 3.2, LON - 0.53],
            "frp": [10.0, 20.0, 5.0, 7.0],
            "source": "x",
        }
    )
    out = daily_features(f, pd.Series({day: 90.0}), LAT, LON, [0, 100, 250, 500], 30)
    r = out.iloc[0]
    assert r["fires_up_r0_100"] == 2 and r["frp_up_r0_100"] == 30.0
    assert r["fires_up_r250_500"] == 1
    assert r["fires_down_r0_100"] == 1
    assert r["fires_all_r0_100"] == 3


def test_lags_follow_calendar_not_row_order():
    df = pd.DataFrame(
        {"date": pd.to_datetime(["2023-11-01", "2023-11-02", "2023-11-04"]), "x": [1.0, 2.0, 4.0]}
    )
    out = add_lags(df, ["x"], [1, 2])
    # 2023-11-04: lag1 = 2023-11-03 (missing -> NaN), lag2 = 2023-11-02 = 2.0
    row = out[out["date"] == "2023-11-04"].iloc[0]
    assert np.isnan(row["x_lag1"]) and row["x_lag2"] == 2.0


def _synthetic(effect: float, seed: int = 0, winters: range = range(2018, 2024)) -> pd.DataFrame:
    """Fake winters where PM2.5 = weather signal + `effect` per 100 upwind fires 1 day earlier."""
    rng = np.random.default_rng(seed)
    dates = pd.DatetimeIndex(
        [d for w in winters for d in pd.date_range(f"{w}-09-27", f"{w + 1}-02-28")]
    )
    n = len(dates)
    weather = pd.DataFrame({"date": dates})
    for c in WEATHER_COLS:
        weather[c] = rng.normal(size=n)
    fire = pd.DataFrame({"date": dates})
    for kind in ("up", "down", "all"):
        fire[f"fires_{kind}_r0_500"] = rng.poisson(150, size=n).astype(float)
        fire[f"frp_{kind}_r0_500"] = fire[f"fires_{kind}_r0_500"] * 3
    lag1 = fire["fires_up_r0_500"].shift(1).fillna(150).to_numpy()
    pm = 150 + 25 * weather["blh_min"] - 15 * weather["wind_speed_10m"] + effect * lag1 / 100
    pm = pm + rng.normal(scale=10, size=n)
    pm_df = pd.DataFrame({"date": dates, "pm25": pm})
    return build_table(pm_df, weather, fire, [1, 2, 3], WINTER), fire


def test_leakage_check_passes_on_real_lags_and_catches_shift():
    table, fire = _synthetic(effect=0.0)
    check_no_leakage(table, fire, "fires_up_r0_500", 1)
    broken = table.copy()
    broken["fires_up_r0_500_lag1"] = broken["fires_up_r0_500"]  # same-day value posing as lag 1
    with pytest.raises(AssertionError):
        check_no_leakage(broken, fire, "fires_up_r0_500", 1)


def test_effect_size_recovers_planted_lag1_effect():
    table, _ = _synthetic(effect=20.0)
    eff = effect_per_100_fires(table, "up")
    lag1 = eff[eff["lag_days"] == 1].iloc[0]
    assert lag1["ci_lo"] < 20.0 < lag1["ci_hi"]
    lag3 = eff[eff["lag_days"] == 3].iloc[0]
    assert lag3["ci_lo"] < 0 < lag3["ci_hi"]  # no planted effect at lag 3


def test_placebo_shows_no_effect_when_only_upwind_fires_matter():
    table, _ = _synthetic(effect=20.0)
    eff = effect_per_100_fires(table, "down")
    assert (eff["ci_lo"] < 0).all() and (eff["ci_hi"] > 0).all()


def test_fire_model_beats_twin_only_when_effect_exists():
    for effect, should_help in ((40.0, True), (0.0, False)):
        table, _ = _synthetic(effect=effect, seed=1)
        specs = model_specs(table, "up")
        preds = leave_one_winter_out(table, specs)
        scores = score_table(preds, specs, block=7, reps=300, seed=0).set_index("model")
        lo = scores.loc["F2_fire_linear", "mae_improvement_lo"]
        assert (lo > 0) == should_help


def test_cross_validation_never_trains_on_the_test_winter():
    table, _ = _synthetic(effect=0.0)
    specs = model_specs(table, "up")[:1]
    preds = leave_one_winter_out(table, specs)
    # Climatology for a winter must use the other winters, not its own monthly mean.
    w = preds["winter"].iloc[0]
    own = table[table["winter"] == w].groupby("month")["pm25"].mean()
    got = preds[preds["winter"] == w].groupby("month")["B1_climatology"].first()
    assert not np.allclose(own.loc[got.index].to_numpy(), got.to_numpy())


def test_metrics_and_bootstrap_shapes():
    m = metrics(np.array([1.0, 2.0, 3.0]), np.array([1.0, 2.0, 4.0]))
    assert m["mae"] == pytest.approx(1 / 3) and m["rmse"] == pytest.approx(np.sqrt(1 / 3))
    idx = block_indices(100, 7, np.random.default_rng(0))
    assert len(idx) == 100 and idx.max() < 100
    assert set(CALENDAR_COLS) <= {"doy_sin", "doy_cos", "weekday"}
