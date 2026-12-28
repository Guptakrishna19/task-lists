# Hardened California Housing Model API (Day 44)

Production-hardened **FastAPI** wrapper for the California Housing `RandomForestRegressor` pipeline with:
- **Structured JSON logging** (`logging_config.py`) writing single-line JSON entries with `timestamp`, `level`, `request_id`, `method`, `path`, `status_code`, and `latency_ms`.
- **Strict Pydantic input validation** (`HousingFeatures`) enforcing numeric bounds matching training data (`AveRooms <= 15`, `AveOccup <= 6`, `AveBedrms <= 3`, `Population <= 10000`, California lat/lon) plus a cross-field rule (`AveBedrms <= AveRooms`).
- **Graceful custom error handlers** for `422` validation errors, `HTTPException` (`503` when model unavailable), and `500` unexpected errors—never leaking raw tracebacks.
- **Request tracing** via `X-Request-ID` response headers matching log entries.

## Note on Scikit-Learn Serialization Compatibility
The original Week 4 `best_model.pkl` files were pickled with `scikit-learn 1.9.0`, which raises `TypeError: __cinit__() takes exactly 4 positional arguments (3 given)` under `scikit-learn 1.10.0`. `train_local_model.py` retrains the same pipeline locally with `compress=3` (`model_sklearn110.pkl`, `2.93 MB`, `RMSE=0.5256`, `R2=0.7939`).

## Project Structure
```text
day-44/
├── exercise.ipynb
└── model-api/
    ├── main.py                # Hardened FastAPI app
    ├── logging_config.py      # Structured JSON logger
    ├── train_local_model.py   # Retrains Week 4 pipeline under local sklearn
    ├── model_sklearn110.pkl   # Saved RandomForest pipeline (sklearn 1.10.0)
    ├── test_api.py            # Automated TestClient checks + log capture
    ├── logs/
    │   └── sample_logs.jsonl  # Clean sample of 15 structured JSON log lines
    └── README.md
```

## How to Run
Start the live server (auto-docs at `http://127.0.0.1:8000/docs`):
```powershell
cd week07-mlops-deployment\day-2\day-44\model-api
..\..\..\..\.venv\Scripts\python.exe -m uvicorn main:app --reload
```

Run the automated test & sample log generator:
```powershell
.\.venv\Scripts\python.exe week07-mlops-deployment\day-2\day-44\model-api\test_api.py
```

## Verified Test Results (`test_api.py`)
| Test Case | HTTP Status | Outcome |
|---|---:|---|
| `GET /health` | `200` | `model_loaded: True`, `california-rf-sklearn1.10` (`2.39 ms`) |
| `POST /predict` (valid payload) | `200` | `predicted_med_house_val: 2.8314` (`$283,140.41`, `98.28 ms`) |
| `POST /predict` (missing `MedInc`) | `422` | Structured JSON validation error (`WARNING` logged) |
| `POST /predict` (out of range: `AveOccup=0, AveRooms=99`) | `422` | Structured JSON validation error (`WARNING` logged) |
| `POST /predict` (`AveBedrms > AveRooms`) | `422` | Cross-field validator caught (`WARNING` logged) |
| `POST /predict` (wrong type: `HouseAge="very old"`) | `422` | Structured JSON validation error (`WARNING` logged) |
| `POST /predict` (model unavailable) | `503` | Clean JSON error with `request_id`, no traceback leaked |

All `15` captured lines in `logs/sample_logs.jsonl` passed `json.loads()`.

## Reflection
- **What was challenging:** Catching the real `scikit-learn 1.9.0 -> 1.10.0` pickle mismatch (`Tree.__cinit__`) and avoiding Windows file-lock errors when resetting an open log handler during tests.
- **What worked well:** Adding `request_id` in middleware links every HTTP response directly to its JSON log lines, and Pydantic's `@model_validator` cleanly blocks impossible inputs before inference.
- **Next steps:** Add rotating log files (`RotatingFileHandler`), pin exact `scikit-learn` versions in deployment artifacts (or export to ONNX), and add pytest coverage on Day 45.
