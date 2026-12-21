# Data contract: every hour of weather must pass this model
# before it enters the system. If the API sends impossible
# data, Pydantic rejects it here instead of poisoning the model.
from datetime import datetime

from pydantic import BaseModel, Field


class HourlyWeatherRecord(BaseModel):
    """One hour of weather, validated."""

    # When this hour starts (local time of the parcel)
    timestamp: datetime
    # Air temperature at 2 meters, in degrees Celsius.
    # Physical range for our use: -40 to 60.
    temperature_c: float = Field(ge=-40.0, le=60.0)
    # Rain during this hour, in millimeters. Never negative.
    precipitation_mm: float = Field(ge=0.0)
    # Solar radiation, in watts per square meter.
    # Zero at night, never negative.
    solar_radiation_wm2: float = Field(ge=0.0)
    # Reference evapotranspiration (FAO method), in millimeters:
    # how much water the atmosphere "asks" from the crop this hour.
    et0_mm: float = Field(ge=0.0)
    # Soil moisture in the first centimeter, as a fraction
    # of volume: 0 = completely dry, 1 = completely saturated.
    soil_moisture: float = Field(ge=0.0, le=1.0)