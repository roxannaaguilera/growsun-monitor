# Tests for the data contract.
# A test is a function that must pass; pytest runs them all.
import pytest
from pydantic import ValidationError

from src.schemas import HourlyWeatherRecord


def test_valid_record_is_accepted():
    # A realistic hour must pass the contract.
    record = HourlyWeatherRecord(
        timestamp="2026-12-21T13:00",
        temperature_c=6.1,
        precipitation_mm=0.4,
        solar_radiation_wm2=76.0,
        et0_mm=0.05,
        soil_moisture=0.327,
    )
    assert record.temperature_c == 6.1


def test_negative_radiation_is_rejected():
    # Solar radiation can never be negative:
    # the contract must reject impossible data.
    with pytest.raises(ValidationError):
        HourlyWeatherRecord(
            timestamp="2026-12-21T13:00",
            temperature_c=6.1,
            precipitation_mm=0.0,
            solar_radiation_wm2=-5.0,
            et0_mm=0.05,
            soil_moisture=0.3,
        )