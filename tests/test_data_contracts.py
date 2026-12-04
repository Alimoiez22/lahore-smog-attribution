import pandas as pd
import pytest

from smog import fires, pm25, weather


def _hourly_pm(hours_per_day: dict[str, int]) -> pd.DataFrame:
    rows = []
    for day, n in hours_per_day.items():
        for h in range(n):
            rows.append({"location_id": 8664, "hour_local": f"{day} {h:02d}:00", "pm25": 100.0 + h})
    return pd.DataFrame(rows)


def test_daily_means_apply_minimum_hours_rule():
    df = _hourly_pm({"2023-11-01": 24, "2023-11-02": 18, "2023-11-03": 17})
    d = pm25.daily_means(df, min_valid_hours=18)
    assert d["date"].dt.strftime("%Y-%m-%d").tolist() == ["2023-11-01", "2023-11-02"]
    assert d.loc[0, "pm25"] == pytest.approx(100 + 11.5)


def test_pm25_contract_rejects_duplicates_and_negatives():
    df = _hourly_pm({"2023-11-01": 2})
    with pytest.raises(ValueError, match="duplicate"):
        pm25.validate_hourly(pd.concat([df, df]))
    bad = df.copy()
    bad.loc[0, "pm25"] = -1
    with pytest.raises(ValueError, match="negative"):
        pm25.validate_hourly(bad)
    with pytest.raises(ValueError, match="missing"):
        pm25.validate_hourly(df.drop(columns="pm25"))


def test_weather_daily_uses_vector_mean_for_direction():
    hours = pd.date_range("2023-11-01", periods=24, freq="h")
    h = pd.DataFrame(
        {
            "hour_local": hours,
            "wind_speed_10m": 2.0,
            "wind_direction_10m": [350.0, 10.0] * 12,
            "wind_speed_100m": 4.0,
            "wind_direction_100m": [350.0, 10.0] * 12,
            "temperature_2m": 15.0,
            "relative_humidity_2m": 70.0,
            "precipitation": 0.1,
            "boundary_layer_height": [300.0] * 23 + [100.0],
        }
    )
    d = weather.daily(h)
    assert d.loc[0, "wind_from_100m"] % 360 == pytest.approx(0, abs=1e-6)
    assert d.loc[0, "precipitation"] == pytest.approx(2.4)
    assert d.loc[0, "blh_min"] == 100.0


def test_weather_contract_rejects_bad_ranges():
    h = pd.DataFrame(
        {
            "hour_local": pd.date_range("2023-11-01", periods=2, freq="h"),
            "wind_direction_10m": [10.0, 400.0],
        }
    )
    with pytest.raises(ValueError, match="outside"):
        weather.validate_hourly(h, ["wind_direction_10m"])


def _firms_rows() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "latitude": [31.6, 31.6, 31.6],
            "longitude": [75.0, 75.0, 75.0],
            "acq_date": ["2023-11-01", "2023-11-01", "2023-10-31"],
            "acq_time": [830, 2030, 2030],  # UTC: 08:30 and 20:30
            "confidence": ["n", "l", "h"],
            "frp": [10.0, 5.0, 3.0],
        }
    )


def test_firms_prepare_filters_confidence_and_converts_to_local_date():
    p = fires.prepare(_firms_rows(), ["n", "h"], "Asia/Karachi")
    assert len(p) == 2  # the low-confidence row is dropped
    # 2023-10-31 20:30 UTC is 2023-11-01 01:30 in Lahore (UTC+5)
    assert sorted(p["date"].dt.strftime("%Y-%m-%d")) == ["2023-11-01", "2023-11-01"]


def test_firms_contract_rejects_negative_frp():
    bad = _firms_rows()
    bad.loc[0, "frp"] = -1
    with pytest.raises(ValueError, match="negative"):
        fires.validate(bad)
