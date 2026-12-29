# Database table for hourly weather records.
# One row = one hour, for one location.
from datetime import datetime

from sqlalchemy import DateTime, Float, Integer, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    # Parent class for all our tables.
    pass


class WeatherRecordRow(Base):
    __tablename__ = "weather_records"

    # Primary key: unique id for each row, created by the database.
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    # Location of the parcel. Part of the identity of the row:
    # the same hour in two places is two different rows.
    latitude: Mapped[float] = mapped_column(Float, index=True)
    longitude: Mapped[float] = mapped_column(Float, index=True)
    # The hour this record describes, local time of the parcel.
    timestamp: Mapped[datetime] = mapped_column(DateTime, index=True)
    # When we downloaded this forecast from Open-Meteo.
    # This is how the product knows the age of its data
    # and can say honestly: "last update was X hours ago".
    # Nullable: old rows created before this column have no value.
    fetched_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    # The measured/forecast values, same as our data contract.
    temperature_c: Mapped[float] = mapped_column(Float)
    precipitation_mm: Mapped[float] = mapped_column(Float)
    solar_radiation_wm2: Mapped[float] = mapped_column(Float)
    et0_mm: Mapped[float] = mapped_column(Float)
    soil_moisture: Mapped[float] = mapped_column(Float)

    # No duplicates: one row per location per hour.
    # If we ingest again, we update the existing row (upsert).
    __table_args__ = (
        UniqueConstraint("latitude", "longitude", "timestamp",
                         name="uq_location_timestamp"),
    )