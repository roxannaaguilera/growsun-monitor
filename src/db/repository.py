# Database connection and operations (repository pattern:
# all SQL lives here, the rest of the app never writes SQL).
import logging
import os
from datetime import datetime, timezone

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from src.db.models import Base, WeatherRecordRow
from src.schemas import HourlyWeatherRecord

logger = logging.getLogger(__name__)

# The database address comes from configuration, never hardcoded.
# In Docker Compose it points to PostgreSQL:
#   postgresql+psycopg://growsun:...@db:5432/growsun
# On a laptop without the variable, it falls back to a local
# SQLite file so development still works with zero setup.
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///data/growsun.db")
engine = create_engine(DATABASE_URL)


def init_db() -> None:
    """Create the tables if they do not exist yet."""
    # SQLite needs its folder to exist before creating the file.
    if DATABASE_URL.startswith("sqlite:///"):
        os.makedirs("data", exist_ok=True)
    Base.metadata.create_all(engine)


def save_records(
    latitude: float,
    longitude: float,
    records: list[HourlyWeatherRecord],
) -> int:
    """Insert new hours, update existing ones (upsert).

    Every save stamps fetched_at with the download moment,
    so the product always knows how old its weather is.
    """
    now = datetime.now(timezone.utc).replace(tzinfo=None)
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
                # Forecast changed: update the values and the age stamp.
                existing.temperature_c = record.temperature_c
                existing.precipitation_mm = record.precipitation_mm
                existing.solar_radiation_wm2 = record.solar_radiation_wm2
                existing.et0_mm = record.et0_mm
                existing.soil_moisture = record.soil_moisture
                existing.fetched_at = now
            else:
                # New hour: insert a new row.
                session.add(
                    WeatherRecordRow(
                        latitude=latitude,
                        longitude=longitude,
                        timestamp=record.timestamp,
                        fetched_at=now,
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


def load_records(
    latitude: float,
    longitude: float,
    limit: int = 168,
) -> tuple[list[HourlyWeatherRecord], datetime | None]:
    """Read the newest saved forecast for a location.

    This is the offline path: when Open-Meteo cannot be reached,
    the product works with the last forecast it saved.
    Returns the records in time order and when they were
    downloaded, so the dashboard can show the data age.
    Empty list and None if nothing was ever saved.
    """
    with Session(engine) as session:
        # Newest hours first, take one forecast window (168 hours),
        # then reverse into chronological order for the analysis.
        rows = session.scalars(
            select(WeatherRecordRow)
            .where(
                WeatherRecordRow.latitude == latitude,
                WeatherRecordRow.longitude == longitude,
            )
            .order_by(WeatherRecordRow.timestamp.desc())
            .limit(limit)
        ).all()
        if not rows:
            return [], None
        fetched_at = max(
            (row.fetched_at for row in rows if row.fetched_at),
            default=None,
        )
        records = [
            HourlyWeatherRecord(
                timestamp=row.timestamp,
                temperature_c=row.temperature_c,
                precipitation_mm=row.precipitation_mm,
                solar_radiation_wm2=row.solar_radiation_wm2,
                et0_mm=row.et0_mm,
                soil_moisture=row.soil_moisture,
            )
            for row in reversed(rows)
        ]
    logger.info(
        "Loaded %d saved records for (%s, %s), fetched at %s",
        len(records), latitude, longitude, fetched_at,
    )
    return records, fetched_at