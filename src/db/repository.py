# Database connection and operations (repository pattern:
# all SQL lives here, the rest of the app never writes SQL).
import logging

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from src.db.models import Base, WeatherRecordRow
from src.schemas import HourlyWeatherRecord

logger = logging.getLogger(__name__)

# SQLite database in one file inside data/.
# Later this URL can point to PostgreSQL without code changes.
DATABASE_URL = "sqlite:///data/growsun.db"
engine = create_engine(DATABASE_URL)


def init_db() -> None:
    """Create the tables if they do not exist yet."""
    Base.metadata.create_all(engine)


def save_records(
    latitude: float,
    longitude: float,
    records: list[HourlyWeatherRecord],
) -> int:
    """Insert new hours, update existing ones (upsert)."""
    with Session(engine) as session:
        for record in records:
            # Look for this exact location + hour.
            existing = session.scalar(
                select(WeatherRecordRow).where(
                    WeatherRecordRow.latitude == latitude,
                    WeatherRecordRow.longitude == longitude,
                    WeatherRecordRow.timestamp == record.timestamp,
                )
            )
            if existing:
                # Forecast changed: update the values.
                existing.temperature_c = record.temperature_c
                existing.precipitation_mm = record.precipitation_mm
                existing.solar_radiation_wm2 = record.solar_radiation_wm2
                existing.et0_mm = record.et0_mm
                existing.soil_moisture = record.soil_moisture
            else:
                # New hour: insert a new row.
                session.add(
                    WeatherRecordRow(
                        latitude=latitude,
                        longitude=longitude,
                        timestamp=record.timestamp,
                        temperature_c=record.temperature_c,
                        precipitation_mm=record.precipitation_mm,
                        solar_radiation_wm2=record.solar_radiation_wm2,
                        et0_mm=record.et0_mm,
                        soil_moisture=record.soil_moisture,
                    )
                )
        session.commit()
    logger.info("Saved %d records for (%s, %s)", len(records), latitude, longitude)
    return len(records)