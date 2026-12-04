from datetime import date

import pytest

from smog import weather
from smog.config import load_settings


@pytest.mark.network
def test_open_meteo_serves_every_configured_variable():
    s = load_settings()
    h = weather.fetch_hourly(
        s.station.latitude,
        s.station.longitude,
        date(2023, 11, 1),
        date(2023, 11, 2),
        s.weather_variables,
        s.timezone,
    )
    weather.validate_hourly(h, s.weather_variables)
    assert len(h) == 48
    assert h["boundary_layer_height"].notna().all()
