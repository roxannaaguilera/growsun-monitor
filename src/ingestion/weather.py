# Ingestion: download the hourly forecast from Open-Meteo
# and validate every hour against the data contract.
import logging
from datetime import datetime

import requests

from src.schemas import HourlyWeatherRecord

# Logger: professional way to report what the program does,
# instead of print() everywhere.
logger = logging.getLogger(__name__)

# Open-Meteo: free weather API, no API key needed.
# This is the forecast endpoint 
OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"


def fetch_weather(
    # Default location: Alcalá de Henares, Spain (our pilot).
    # Any latitude/longitude in the world works.
    latitude: float = 40.4818,
    longitude: float = -3.3643,
    # 7 days = 168 hours: firm decisions for 48-72h,
    # weekly planning for days 4-7.
    forecast_days: int = 7,
) -> list[HourlyWeatherRecord]:
    """Download the hourly forecast for any location and validate every hour."""
    # Query parameters sent to the API.
    params = {
        "latitude": latitude,
        "longitude": longitude,
        # The variables we need, hour by hour.
        "hourly": [
            "temperature_2m",
            "precipitation",
            "shortwave_radiation",
            "et0_fao_evapotranspiration",
            "soil_moisture_0_to_1cm",
        ],
        "forecast_days": forecast_days,
        # Detect the timezone from the coordinates, so timestamps
        # are always local time for the parcel, anywhere on Earth.
        "timezone": "auto",
    }

    # HTTP GET request. timeout=15: never hang forever
    # waiting for a server that does not answer.
    response = requests.get(OPEN_METEO_URL, params=params, timeout=15)
    # If the API returns an error (404, 500...), fail loudly here
    # instead of processing garbage data.
    response.raise_for_status()

    # The API returns parallel arrays: hourly["time"][i],
    # hourly["temperature_2m"][i], etc. all describe hour i.
    hourly = response.json()["hourly"]

    records = []
    # enumerate gives us the index i and the time string together.
    for i, time_str in enumerate(hourly["time"]):
        # Build one validated record per hour.
        # If any value breaks the contract, Pydantic raises here.
        record = HourlyWeatherRecord(
            timestamp=datetime.fromisoformat(time_str),
            temperature_c=hourly["temperature_2m"][i],
            precipitation_mm=hourly["precipitation"][i],
            solar_radiation_wm2=hourly["shortwave_radiation"][i],
            et0_mm=hourly["et0_fao_evapotranspiration"][i],
            soil_moisture=hourly["soil_moisture_0_to_1cm"][i],
        )
        records.append(record)

    logger.info("Validated %d hourly records", len(records))
    return records


# This block runs only when we execute the file directly:
#   python -m src.ingestion.weather
# It does not run when another module imports fetch_weather.
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    weather = fetch_weather()
    print(f"Total records: {len(weather)}")
    for record in weather[:3]:
        print(record)