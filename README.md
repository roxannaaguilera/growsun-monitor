#  GrowSun Monitor

**Monitors weather, soil moisture, and solar energy to recommend when to irrigate, explained by a local LLM.**

---

##  The Problem
Irrigation is one of the biggest costs in Mediterranean agriculture: water is scarce and pumping it costs electricity. A farmer or technician decides every day when to irrigate and for how long, often by habit. **GrowSun Monitor** turns weather and energy data into one clear recommendation: *irrigate at this time, for this many hours, using solar energy*.

##  Data
* **Source:** [Open-Meteo API](https://open-meteo.com "Open-Meteo Weather API") (free, no API key), 7-day (168-hour) hourly forecast.
* **Two decision levels:**
  1. **Firm operational decisions (next 48–72 hours):** High forecast reliability for scheduling pumping windows and frost/heat alerts.
  2. **Weekly water-energy planning (days 4–7):** Trend analysis to avoid unnecessary irrigation (e.g., if rain is forecast on day 5, the system avoids irrigating on day 3).
* **Pilot location:** Alcalá de Henares, Madrid (`40.4818, -3.3643`).
* **Variables:**
  * Temperature at 2 m (°C)
  * Precipitation (mm)
  * Shortwave solar radiation (W/m²)
  * Reference evapotranspiration $ET_0$ (mm, FAO method)
  * Soil moisture 0–1 cm ($\text{m}^3/\text{m}^3$)

##  How It Works
1. **Ingestion & Storage:** Python ingests, cleans, and validates the data (`Pydantic`) and stores it in SQL (`SQLAlchemy`).
2. **Deterministic Scientific Model:** Calculates the crop water balance (FAO-56) and finds the optimal solar pumping window (`pandas` / `numpy`). **All numbers come strictly from this model.**
3. **Local LLM + RAG:** A local LLM (`Ollama`) with Retrieval-Augmented Generation (`ChromaDB`) over technical and regulatory documents explains the recommendation in plain language. **The LLM never calculates and never invents numbers.**
4. **API & Visualization:** `FastAPI` exposes the system as a REST API; a `Streamlit` dashboard visualizes the time series and decisions.

##  Limitations
* **Forecast vs. Hardware:** Uses numerical weather prediction data rather than physical field sensors on a real farm.
* **Explicit Assumptions:** Modeled for one pilot parcel with stated parameters (crop type, area in hectares, installed solar kWp), avoiding hidden assumptions.
* **Forecast Uncertainty:** Weather forecast reliability decreases after day 3, especially for convective rain; that is why decisions are explicitly split into 48–72 hours and days 4–7.
* **Decision Support:** It explores scenarios and recommends actions; it does not replace an agronomist or prove causality.

##  Status
**In construction, step by step:**
- [x] Repository setup and data source definition
- [ ] Data ingestion with Pydantic validation (7-day Open-Meteo)
- [ ] SQL persistence layer (`SQLAlchemy`)
- [ ] Deterministic water-energy model (48–72h operational + 7-day trend)
- [ ] Local LLM (`Ollama`) + RAG (`ChromaDB`) integration
- [ ] `FastAPI` endpoints & `Streamlit` dashboard
- [ ] Automated tests (`pytest`) & `Docker` containerization
