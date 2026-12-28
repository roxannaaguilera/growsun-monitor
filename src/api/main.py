# FastAPI application: exposes the scientific model as an API.
import logging

from fastapi import FastAPI, HTTPException

from src.core.water_balance import analyze
from src.ingestion.weather import fetch_weather
from src.schemas import AnalysisResult
from src.llm.explainer import explain
from src.rag.answer import answer_question
from fastapi.responses import FileResponse

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="GrowSun Monitor",
    description="Predictive solar irrigation copilot",
    version="0.1.0",
)

@app.get("/forecast")
def forecast(
    latitude: float = 40.4818,
    longitude: float = -3.3643,
) -> list[dict]:
    """Return the 7-day hourly forecast for the dashboard charts.

    The dashboard draws radiation, rain and soil moisture
    from these 168 records.
    """
    # Reuse the same ingestion the analysis uses.
    records = fetch_weather(latitude=latitude, longitude=longitude)
    # model_dump() converts each Pydantic record into a plain
    # dictionary, which FastAPI sends as JSON.
    return [record.model_dump() for record in records]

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
    """Full recommendation: analysis plus LLM explanation."""
    records = fetch_weather(latitude, longitude)
    result = analyze(records, crop_type=crop_type, area_ha=area_ha)
    return {
        "analysis": result.model_dump(),
        "recommendation": explain(result, language=language),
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
    """
    try:
        records = fetch_weather(latitude, longitude)
        return analyze(records, crop_type=crop_type, area_ha=area_ha)
    except ValueError as error:
        # Bad input (unknown crop) is the client's fault: 400.
        raise HTTPException(status_code=400, detail=str(error))

@app.get("/")
def dashboard() -> FileResponse:
    """Return the dashboard HTML page."""
    return FileResponse("static/index.html")
    