# FastAPI application: exposes the scientific model as an API.
import logging
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from src.core.water_balance import analyze
from src.db.repository import init_db, load_records, save_records
from src.ingestion.weather import fetch_weather
from src.llm.explainer import explain
from src.rag.answer import answer_question
from src.schemas import AnalysisResult, HourlyWeatherRecord

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="GrowSun Monitor",
    description="Predictive solar irrigation copilot",
    version="0.1.0",
)

# Create the tables at startup if they do not exist yet.
# In Docker Compose this creates them in PostgreSQL.
init_db()


def get_weather(
    latitude: float,
    longitude: float,
) -> tuple[list[HourlyWeatherRecord], dict]:
    """Weather, cache-first: sync when possible, survive offline.

    Online: download the fresh forecast from Open-Meteo and save
    it in the database with its download time (sync).
    Offline: Open-Meteo fails, so serve the newest saved
    forecast instead of crashing, and report its age honestly.
    Returns the records plus metadata the dashboard shows:
    where the data came from and when it was last updated.
    """
    try:
        # Sync path: fresh data, saved for later offline use.
        records = fetch_weather(latitude=latitude, longitude=longitude)
        save_records(latitude, longitude, records)
        return records, {
            "source": "live",
            "last_update": datetime.now(timezone.utc).isoformat(),
            "offline": False,
        }
    except Exception as error:
        # Offline path: no connection is a normal farm condition,
        # not a crash. Fall back to the saved forecast.
        logger.warning("Open-Meteo unreachable (%s); using saved data", error)
        records, fetched_at = load_records(latitude, longitude)
        if not records:
            # Nothing saved yet and no connection: say so clearly.
            raise HTTPException(
                status_code=503,
                detail="No connection and no saved weather data yet. "
                       "Connect once to sync the forecast.",
            )
        return records, {
            "source": "saved",
            "last_update": fetched_at.isoformat() if fetched_at else None,
            "offline": True,
        }


@app.get("/forecast")
def forecast(
    latitude: float = 40.4818,
    longitude: float = -3.3643,
) -> list[dict]:
    """Return the 7-day hourly forecast for the dashboard charts.

    The dashboard draws radiation, rain and soil moisture
    from these 168 records. Works offline with saved data.
    """
    records, _meta = get_weather(latitude, longitude)
    # model_dump() converts each Pydantic record into a plain
    # dictionary, which FastAPI sends as JSON.
    return [record.model_dump() for record in records]


@app.get("/weather-status")
def weather_status(
    latitude: float = 40.4818,
    longitude: float = -3.3643,
) -> dict:
    """Tell the dashboard how fresh the weather data is.

    The dashboard shows this as: "Last weather update: ...
    Working offline with saved data." Honest age, always.
    """
    _records, meta = get_weather(latitude, longitude)
    return meta


@app.get("/ask")
def ask(question: str, language: str = "es") -> dict:
    """Answer a question from the technical documents (RAG)."""
    return answer_question(question, language=language)


@app.get("/recommend")
def recommend(
    latitude: float = 40.4818,
    longitude: float = -3.3643,
    crop_type: str = "olive",
    area_ha: float = 5.0,
    language: str = "en",
) -> dict:
    """Full recommendation: analysis plus LLM explanation.

    Includes the weather metadata, so the customer always
    knows if the decision used fresh or saved data.
    """
    records, meta = get_weather(latitude, longitude)
    result = analyze(records, crop_type=crop_type, area_ha=area_ha)
    return {
        "analysis": result.model_dump(),
        "recommendation": explain(result, language=language),
        "weather": meta,
    }


@app.get("/health")
def health() -> dict:
    """Simple check: is the API alive?"""
    return {"status": "ok"}


@app.get("/analyze", response_model=AnalysisResult)
def analyze_location(
    latitude: float = 40.4818,
    longitude: float = -3.3643,
    crop_type: str = "olive",
    area_ha: float = 5.0,
) -> AnalysisResult:
    """Fetch the forecast and run the water balance.

    Any latitude/longitude in the world; default Alcalá de Henares.
    Works offline with the saved forecast.
    """
    try:
        records, _meta = get_weather(latitude, longitude)
        return analyze(records, crop_type=crop_type, area_ha=area_ha)
    except HTTPException:
        # Our own clear offline message passes through untouched.
        raise
    except ValueError as error:
        # Bad input (unknown crop) is the client's fault: 400.
        raise HTTPException(status_code=400, detail=str(error))


@app.get("/")
def dashboard() -> FileResponse:
    """Return the dashboard HTML page."""
    return FileResponse("static/index.html")