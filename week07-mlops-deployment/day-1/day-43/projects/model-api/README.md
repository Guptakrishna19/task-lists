# California Housing Price API (Day 43 — FastAPI)

Wraps the Week 4 Day 28 scikit-learn `Pipeline` (`week04-machine-learning/day-7/day-28/best_model.pkl`) in a FastAPI REST API so any app or browser can request house-price predictions over HTTP.

## Files
- `../../exercises.py` — warm-up endpoints covering path params, query params, Pydantic validation, and startup model loading.
- `main.py` — production-style FastAPI server exposing `/`, `/health`, `/predict`, and auto-generated docs at `/docs`.
- `test_api.py` — automated checks covering normal predictions and 5 edge/error cases.

## How to Run
From `week07-mlops-deployment/day-1/day-43/projects/model-api/`:

```bash
uvicorn main:app --reload
```

Then open:
- Auto-generated interactive docs: `http://127.0.0.1:8000/docs`
- Health check: `http://127.0.0.1:8000/health`

To run the exercises server instead, from `week07-mlops-deployment/day-1/day-43/`:

```bash
uvicorn exercises:app --reload
```

## Example Request (`POST /predict`)
```json
{
  "MedInc": 5.0,
  "HouseAge": 25.0,
  "AveRooms": 6.0,
  "AveBedrms": 1.1,
  "Population": 1200.0,
  "AveOccup": 2.8,
  "Latitude": 34.05,
  "Longitude": -118.24
}
```

## Example Response
```json
{
  "predicted_med_house_val": 2.4804,
  "predicted_price_usd": 248042.14,
  "engineered_features": {
    "RoomsPerHousehold": 2.1429,
    "BedroomsPerRoom": 0.1833,
    "PopPerHousehold": 428.5714
  },
  "model_name": "day-28/best_model.pkl (RandomForestRegressor Pipeline)",
  "note": null
}
```

## Automated Test Results (`python test_api.py`)
All 9 checks passed:
- `GET /health` -> `ok` (`model_loaded=True`)
- `GET /docs` -> `200` (Swagger UI reachable)
- `POST /predict` (normal LA house) -> `$248,042.14`
- `POST /predict` (high-income SF house) -> `$481,688.75`
- `POST /predict` (missing `MedInc`) -> `422`
- `POST /predict` (string `HouseAge`) -> `422`
- `POST /predict` (negative `MedInc`) -> `422`
- `POST /predict` (`AveBedrms > AveRooms`) -> `422`
- `POST /predict` (coordinates outside California) -> `422`

## Self-Review & Reflection
- **What was tricky:** Checking the exact 11 features the saved Week 4 `best_model.pkl` expects—callers only send the 8 raw house inputs, so the API had to compute the 3 ratio features (`RoomsPerHousehold`, `BedroomsPerRoom`, `PopPerHousehold`) in the exact training column order.
- **What worked well:** Loading `best_model.pkl` once at startup via FastAPI `lifespan` keeps requests fast and avoids reloading from disk on every call. Pydantic field bounds plus a custom validator (`AveBedrms <= AveRooms`) cleanly reject bad requests with `422` before they ever touch the model.
- **What remains:** Add batch prediction (`/predict-batch`), structured request logging, and package the API in a Dockerfile (next steps in Week 7).
