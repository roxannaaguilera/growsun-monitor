# LLM explanation layer: the model explains, never calculates.
# The code decides; the LLM only phrases the decision.
import logging
import os

import requests

from src.schemas import AnalysisResult

logger = logging.getLogger(__name__)

# Ollama runs locally. In Docker this becomes http://ollama:11434,
# configured by environment variable, not by code changes.
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2:3b")

# Less than half an hour of pumping is not worth starting the pump.
MIN_PUMP_HOURS = 0.5

# Language codes to names: small models follow names better than codes.
LANGUAGES = {
    "en": "English",
    "es": "Spanish (español)",
}


def explain(result: AnalysisResult, language: str = "en") -> str:
    """Ask the local LLM to phrase the decision in plain language."""
    # The code decides. The LLM only phrases the decision.
    if result.pump_hours < MIN_PUMP_HOURS:
        verdict = (
            "DECISION: Do NOT irrigate. The deficit is too small "
            "to justify starting the pump. Rain covers almost all "
            "the crop need. Check again tomorrow."
        )
    else:
        verdict = (
            f"DECISION: Irrigate for {result.pump_hours} hours, "
            f"starting at {result.optimal_window_start}, "
            "during the best solar window."
        )

    language_name = LANGUAGES.get(language, language)
    prompt = f"""You are an agricultural assistant.
    Write exactly 3 short sentences for a farmer.
    Write ONLY in {language_name}. Do not write any introduction.
    Sentence 1: the decision.
    Sentence 2: the reason, using the numbers.
    Sentence 3: what to do next.

{verdict}

Crop: {result.crop_type}
Crop water need (72 h): {result.crop_water_need_mm} mm
Effective rain: {result.effective_rain_mm} mm
Net deficit: {result.net_deficit_mm} mm = {result.net_deficit_m3} cubic meters
Frost alert: {result.frost_alert} (minimum {result.min_temp_c} C)

Now write the 3 sentences:"""

    response = requests.post(
        f"{OLLAMA_BASE_URL}/api/generate",
        json={
            "model": OLLAMA_MODEL,
            "prompt": prompt,
            "stream": False,
            # Low temperature: obedient, not creative.
            # We want the decision phrased, not reinvented.
            "options": {"temperature": 0.2},
        },
        timeout=120,
    )
    response.raise_for_status()
    text = response.json()["response"].strip()
    logger.info("LLM explanation generated (%d characters)", len(text))
    return text