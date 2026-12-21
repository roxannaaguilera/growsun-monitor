# Tests for the scientific model.
from datetime import datetime, timedelta

from src.core.water_balance import analyze
from src.schemas import HourlyWeatherRecord


def make_records(precipitation_mm: float) -> list[HourlyWeatherRecord]:
    """Build 72 fake hours with constant rain."""
    start = datetime(2026, 12, 21)
    return [
        HourlyWeatherRecord(
            timestamp=start + timedelta(hours=i),
            temperature_c=10.0,
            precipitation_mm=precipitation_mm,
            solar_radiation_wm2=100.0,
            et0_mm=0.1,
            soil_moisture=0.3,
        )
        for i in range(72)
    ]


def test_heavy_rain_means_no_irrigation():
    # With heavy rain, the deficit must be zero:
    # extra rain is not negative irrigation.
    result = analyze(make_records(precipitation_mm=5.0))
    assert result.net_deficit_mm == 0.0
    assert result.pump_hours == 0.0
    assert result.optimal_window_start is None
    