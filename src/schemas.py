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

class AnalysisResult(BaseModel):
    """Output of the scientific model. All numbers come from here.

    The LLM never calculates; it only explains these results.
    """

    # Which crop and its FAO-56 coefficient.
    crop_type: str
    kc_factor: float
    # Water balance over the decision horizon (72 hours).
    total_et0_mm: float
    crop_water_need_mm: float
    effective_rain_mm: float
    net_deficit_mm: float
    net_deficit_m3: float
    pump_hours: float
    # Best solar window to pump. None if no irrigation is needed.
    optimal_window_start: str | None
    optimal_window_end: str | None
    # Frost alert and temperature extremes.
    frost_alert: bool
    min_temp_c: float
    max_temp_c: float    