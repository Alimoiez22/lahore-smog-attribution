import numpy as np
import pytest

from smog.geo import (
    angle_diff_deg,
    bearing_deg,
    haversine_km,
    is_downwind,
    is_upwind,
    ring_index,
    vector_mean_direction,
)

LAHORE = (31.560078, 74.33589)


def test_haversine_lahore_to_amritsar_is_about_50_km():
    # Amritsar city centre (31.634, 74.872): known straight-line distance ~51 km.
    d = haversine_km(*LAHORE, 31.634, 74.872)
    assert 48 < float(d) < 54


def test_bearing_cardinal_directions():
    lat, lon = LAHORE
    assert bearing_deg(lat, lon, lat + 1, lon) == pytest.approx(0, abs=0.5)
    assert bearing_deg(lat, lon, lat, lon + 1) == pytest.approx(90, abs=1)
    assert bearing_deg(lat, lon, lat - 1, lon) == pytest.approx(180, abs=0.5)
    assert bearing_deg(lat, lon, lat, lon - 1) == pytest.approx(270, abs=1)


def test_angle_diff_wraps_around_north():
    assert angle_diff_deg(350, 10) == pytest.approx(20)
    assert angle_diff_deg(10, 350) == pytest.approx(20)
    assert angle_diff_deg(0, 180) == pytest.approx(180)


def test_upwind_means_fire_lies_where_wind_comes_from():
    # Wind FROM the east (90°): a fire to the east is upwind, a fire to the west is downwind.
    assert is_upwind(90, 90, 30)
    assert not is_upwind(270, 90, 30)
    assert is_downwind(270, 90, 30)
    assert not is_downwind(90, 90, 30)
    # Tolerance edge
    assert is_upwind(120, 90, 30) and not is_upwind(121, 90, 30)


def test_ring_index_edges_and_outside():
    idx = ring_index(np.array([0, 99.9, 100, 249, 250, 499.9, 500, 800]), [0, 100, 250, 500])
    assert idx.tolist() == [0, 0, 1, 1, 2, 2, -1, -1]


def test_vector_mean_direction_handles_north_wrap():
    assert vector_mean_direction([350, 10]) == pytest.approx(0, abs=1e-6) or vector_mean_direction(
        [350, 10]
    ) == pytest.approx(360, abs=1e-6)
    assert vector_mean_direction([80, 100]) == pytest.approx(90)
    assert np.isnan(vector_mean_direction([0, 180]))
    # Speed weighting: a strong easterly beats a weak westerly.
    assert vector_mean_direction([90, 270], [10, 1]) == pytest.approx(90)
