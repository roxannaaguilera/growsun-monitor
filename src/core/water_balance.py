# Scientific core: deterministic calculations.
# The LLM never calculates; it only explains these results.
import logging

from src.schemas import AnalysisResult, HourlyWeatherRecord

logger = logging.getLogger(__name__)

# Crop coefficients (Kc) from FAO-56:
# how much water each crop uses compared to reference grass.
CROP_KC = {
    "olive": 0.65,
    "cereal": 0.85,
    "corn": 1.15,
    "vegetables": 1.05,
}

# Assumptions, stated openly (never hidden):
PUMP_FLOW_M3H = 35.0        # pump flow, cubic meters per hour
RAIN_EFFECTIVENESS = 0.80   # 80% of rain reaches the roots
FROST_THRESHOLD_C = 2.0     # frost alert below this temperature


def analyze(
    records: list[HourlyWeatherRecord],
    crop_type: str = "olive",
    area_ha: float = 5.0,
    decision_hours: int = 72,
) -> AnalysisResult:
    """Water balance and best solar pumping window.

    Firm decision horizon: next 72 hours.
    Days 4-7 are weekly planning, not used for the pump order.
    """
    if crop_type not in CROP_KC:
        raise ValueError(f"Unknown crop: {crop_type}. Options: {list(CROP_KC)}")
    if not records:
        raise ValueError("No weather records to analyze")

    # Only the firm decision horizon drives the recommendation.
    window = records[:decision_hours]
    kc = CROP_KC[crop_type]

    # 1. Water balance (FAO-56)
    total_et0 = sum(r.et0_mm for r in window)
    crop_need = total_et0 * kc
    effective_rain = sum(r.precipitation_mm for r in window) * RAIN_EFFECTIVENESS
    # Deficit cannot be negative: extra rain is not negative irrigation.
    net_deficit_mm = max(0.0, crop_need - effective_rain)
    # 1 mm of water over 1 hectare = 10 cubic meters.
    net_deficit_m3 = net_deficit_mm * 10.0 * area_ha
    pump_hours = round(net_deficit_m3 / PUMP_FLOW_M3H, 1)

    # 2. Best solar window: continuous block of hours with
    #    the highest total radiation, long enough to pump.
    block = max(1, int(pump_hours + 0.999))  # round up to whole hours
    best_start = None
    best_radiation = -1.0
    if pump_hours > 0:
        for start in range(len(window) - block + 1):
            total = sum(r.solar_radiation_wm2 for r in window[start:start + block])
            if total > best_radiation:
                best_radiation = total
                best_start = start

    window_start = window[best_start].timestamp.isoformat() if best_start is not None else None
    window_end = (
        window[best_start + block - 1].timestamp.isoformat()
        if best_start is not None else None
    )

    # 3. Frost alert over the decision horizon.
    min_temp = min(r.temperature_c for r in window)
    max_temp = max(r.temperature_c for r in window)

    result = AnalysisResult(
        crop_type=crop_type,
        kc_factor=kc,
        total_et0_mm=round(total_et0, 2),
        crop_water_need_mm=round(crop_need, 2),
        effective_rain_mm=round(effective_rain, 2),
        net_deficit_mm=round(net_deficit_mm, 2),
        net_deficit_m3=round(net_deficit_m3, 1),
        pump_hours=pump_hours,
        optimal_window_start=window_start,
        optimal_window_end=window_end,
        frost_alert=min_temp <= FROST_THRESHOLD_C,
        min_temp_c=min_temp,
        max_temp_c=max_temp,
    )
    logger.info("Analysis: deficit %.1f m3, pump %.1f h", net_deficit_m3, pump_hours)
    return result