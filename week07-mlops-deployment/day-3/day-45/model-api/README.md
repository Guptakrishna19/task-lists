# Dockerized California Housing Model API (Day 45)

Self-contained **Docker** packaging for the hardened FastAPI California Housing prediction service (`model_sklearn110.pkl`, `2.93 MB`, pinned to `scikit-learn==1.10.0`).

## Project Structure
```text
day-45/
├── exercise.ipynb
└── model-api/
    ├── Dockerfile             # python:3.12-slim, layer caching, non-root user, HEALTHCHECK
    ├── .dockerignore          # excludes .env, .venv, caches, logs, tests, git files
    ├── requirements.txt       # minimal pinned runtime dependencies
    ├── main.py                # FastAPI app configured via env vars (stdout JSON logs)
    ├── logging_config.py      # LOG_LEVEL-aware JSON formatter
    ├── model_sklearn110.pkl   # compressed RandomForest pipeline (2.93 MB)
    ├── test_container_app.py  # pytest verification (normal, env overrides, 422, 503)
    └── README.md
```

## Build & Run (One `docker run` Command)

### 1. Build the Image
```powershell
cd week07-mlops-deployment\day-3\day-45\model-api
docker build -t california-housing-api:v1 .
```

### 2. Run the Container (Default Settings)
```powershell
docker run --rm -p 8001:8000 --name housing-api california-housing-api:v1
```
*(Port `8001` on your host forwards to `8000` inside the container, avoiding Windows `WinError 10013` on reserved port `8000`.)*

### 3. Run with Custom Environment Variables
```powershell
docker run --rm -p 8001:8000 `
  -e LOG_LEVEL=DEBUG `
  -e MODEL_VERSION=v1.0-docker `
  --name housing-api `
  california-housing-api:v1
```

### 4. Test the Running Container
- Interactive docs: `http://127.0.0.1:8001/docs`
- Health check: `http://127.0.0.1:8001/health`
- Sample request:
```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:8001/predict" -Method Post -ContentType "application/json" -Body '{"MedInc":5.2,"HouseAge":24,"AveRooms":6.1,"AveBedrms":1.1,"Population":850,"AveOccup":2.8,"Latitude":37.77,"Longitude":-122.42}'
```
- View structured JSON logs:
```powershell
docker logs housing-api
```

## Key Docker Best Practices Applied
- **Slim base (`python:3.12-slim`):** Keeps image smaller and faster than full `python:3.12`.
- **Layer caching:** `COPY requirements.txt .` + `pip install --no-cache-dir` run *before* copying `.py` files so code edits rebuild quickly.
- **Minimal pinned deps:** Only 6 runtime packages (`fastapi`, `uvicorn`, `pydantic`, `joblib`, `pandas`, `scikit-learn==1.10.0`)—prevents pickle version mismatches.
- **Non-root user (`appuser`):** Avoids running the API server as `root`.
- **Stdout JSON logging:** Leaves `LOG_FILE` unset by default so `docker logs` captures structured JSON automatically.
- **`.dockerignore`:** Blocks `.env`, `.venv/`, `__pycache__/`, `.git/`, `logs/`, notebooks, and test files from entering the image.
- **`HEALTHCHECK`:** Periodically probes `/health` inside the container.

## Verification Status
- **Local `pytest`:** `pytest -v test_container_app.py` passed **`3/3` in `2.96s`** (covering `/health`, `/predict`, `MODEL_VERSION` & `LOG_LEVEL` env-var overrides, `422` validation & cross-field checks, and `503` missing-model handling).
- **Live Docker build & run (Docker `29.10.2`):**
  - Built image `california-housing-api:v1` (**`686MB`**, built in `1m50s`).
  - Launched container with `-p 8001:8000 -e LOG_LEVEL=INFO -e MODEL_VERSION=v1.0-docker`.
  - `GET /health` -> **`200`** (`model_loaded: true`, `model_version: "v1.0-docker"`, `1.28 ms`).
  - `POST /predict` (valid payload) -> **`200`** (`predicted_med_house_val: 2.8314`, `estimated_usd: 283140.41`, `87.03 ms`).
  - `POST /predict` (`AveBedrms > AveRooms`) -> **`422`** (`validation_error` logged as `WARNING`, `0.58 ms`).
  - Confirmed structured JSON logs appeared directly in `docker logs housing-api`.
