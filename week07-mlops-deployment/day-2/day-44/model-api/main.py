"""Hardened FastAPI service wrapping the Week 4 California Housing model."""

from contextlib import asynccontextmanager
from pathlib import Path
import time
from typing import Any, Dict, List, Optional
import uuid

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
import joblib
import pandas as pd
from pydantic import BaseModel, Field, model_validator

from logging_config import setup_logging

BASE_DIR = Path(__file__).resolve().parent
LOG_FILE = BASE_DIR / "logs" / "api.jsonl"
MODEL_VERSION = "california-rf-sklearn1.10"

# Uses locally retrained pipeline (Week 4 best_model.pkl was pickled in sklearn 1.9.0
# and raises Tree.__cinit__ TypeError under sklearn 1.10.0).
DEFAULT_MODEL_PATH = BASE_DIR / "model_sklearn110.pkl"

FEATURE_ORDER = [
    "MedInc",
    "HouseAge",
    "AveRooms",
    "AveBedrms",
    "Population",
    "AveOccup",
    "Latitude",
    "Longitude",
    "RoomsPerHousehold",
    "BedroomsPerRoom",
    "PopPerHousehold",
]

logger = setup_logging(LOG_FILE)
model_state: Dict[str, Any] = {"model": None, "model_path": str(DEFAULT_MODEL_PATH)}


class HousingFeatures(BaseModel):
    """Validated input schema matching California Housing training ranges."""

    MedInc: float = Field(..., gt=0, le=20, description="Median income (in $10,000s)")
    HouseAge: float = Field(..., ge=0, le=100, description="Median house age in years")
    AveRooms: float = Field(..., gt=0, le=15, description="Average rooms per household")
    AveBedrms: float = Field(..., gt=0, le=3, description="Average bedrooms per household")
    Population: float = Field(..., gt=0, le=10000, description="Block group population")
    AveOccup: float = Field(..., gt=0, le=6, description="Average occupants per household")
    Latitude: float = Field(..., ge=32.0, le=42.5, description="California latitude")
    Longitude: float = Field(..., ge=-125.0, le=-114.0, description="California longitude")

    @model_validator(mode="after")
    def check_bedrooms_not_exceed_rooms(self) -> "HousingFeatures":
        if self.AveBedrms > self.AveRooms:
            raise ValueError(
                f"AveBedrms ({self.AveBedrms}) cannot exceed AveRooms ({self.AveRooms})."
            )
        return self


class PredictionResponse(BaseModel):
    predicted_med_house_val: float
    estimated_usd: float
    model_version: str
    request_id: str


class ErrorResponse(BaseModel):
    error: str
    detail: Any
    request_id: str


def build_feature_frame(features: HousingFeatures) -> pd.DataFrame:
    """Compute engineered features in the exact column order expected by the model."""
    row = {
        "MedInc": features.MedInc,
        "HouseAge": features.HouseAge,
        "AveRooms": features.AveRooms,
        "AveBedrms": features.AveBedrms,
        "Population": features.Population,
        "AveOccup": features.AveOccup,
        "Latitude": features.Latitude,
        "Longitude": features.Longitude,
        "RoomsPerHousehold": features.AveRooms / features.AveOccup,
        "BedroomsPerRoom": features.AveBedrms / features.AveRooms,
        "PopPerHousehold": features.Population / features.AveOccup,
    }
    return pd.DataFrame([row], columns=FEATURE_ORDER)


@asynccontextmanager
async def lifespan(app: FastAPI):
    model_path = Path(model_state["model_path"])
    try:
        if not model_path.is_file():
            raise FileNotFoundError(f"Model artifact not found at {model_path}")
        model_state["model"] = joblib.load(model_path)
        logger.info(
            "model_loaded",
            extra={"model_version": MODEL_VERSION, "model_path": str(model_path)},
        )
    except Exception as exc:
        model_state["model"] = None
        logger.error(
            "model_load_failed",
            extra={"error_type": type(exc).__name__, "error": str(exc)},
        )
    yield
    logger.info("server_shutdown", extra={"model_version": MODEL_VERSION})


app = FastAPI(
    title="Hardened California Housing Model API",
    version="1.0.0",
    description="Day 44 FastAPI service with structured JSON logging, input validation, and graceful errors.",
    lifespan=lifespan,
)


@app.middleware("http")
async def request_logging_middleware(request: Request, call_next):
    request_id = uuid.uuid4().hex[:8]
    request.state.request_id = request_id
    t0 = time.perf_counter()
    try:
        response = await call_next(request)
    except Exception as exc:
        latency_ms = round((time.perf_counter() - t0) * 1000, 2)
        logger.error(
            "unhandled_middleware_error",
            extra={
                "request_id": request_id,
                "method": request.method,
                "path": request.url.path,
                "latency_ms": latency_ms,
                "error_type": type(exc).__name__,
            },
        )
        raise
    latency_ms = round((time.perf_counter() - t0) * 1000, 2)
    response.headers["X-Request-ID"] = request_id
    level_fn = logger.info if response.status_code < 400 else logger.warning
    level_fn(
        "http_request",
        extra={
            "request_id": request_id,
            "method": request.method,
            "path": request.url.path,
            "status_code": response.status_code,
            "latency_ms": latency_ms,
        },
    )
    return response


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    request_id = getattr(request.state, "request_id", "unknown")
    clean_errors: List[Dict[str, Any]] = [
        {"loc": list(e.get("loc", ())), "msg": e.get("msg", ""), "type": e.get("type", "")}
        for e in exc.errors()
    ]
    logger.warning(
        "validation_error",
        extra={
            "request_id": request_id,
            "path": request.url.path,
            "error_count": len(clean_errors),
        },
    )
    return JSONResponse(
        status_code=422,
        content={
            "error": "Invalid input payload",
            "detail": clean_errors,
            "request_id": request_id,
        },
    )


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    request_id = getattr(request.state, "request_id", "unknown")
    logger.warning(
        "http_exception",
        extra={
            "request_id": request_id,
            "path": request.url.path,
            "status_code": exc.status_code,
            "detail": str(exc.detail),
        },
    )
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": "Request failed",
            "detail": exc.detail,
            "request_id": request_id,
        },
    )


@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception):
    request_id = getattr(request.state, "request_id", "unknown")
    logger.error(
        "internal_server_error",
        extra={
            "request_id": request_id,
            "path": request.url.path,
            "error_type": type(exc).__name__,
            "error": str(exc),
        },
    )
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "detail": "An unexpected error occurred. Reference request_id in logs.",
            "request_id": request_id,
        },
    )


@app.get("/health")
def health_check(request: Request):
    loaded = model_state["model"] is not None
    if not loaded:
        raise HTTPException(
            status_code=503,
            detail="Model artifact is unavailable. Check server logs.",
        )
    return {
        "status": "ok",
        "model_loaded": True,
        "model_version": MODEL_VERSION,
        "request_id": request.state.request_id,
    }


@app.post(
    "/predict",
    response_model=PredictionResponse,
    responses={422: {"model": ErrorResponse}, 500: {"model": ErrorResponse}, 503: {"model": ErrorResponse}},
)
def predict(features: HousingFeatures, request: Request):
    model = model_state["model"]
    if model is None:
        raise HTTPException(
            status_code=503,
            detail="Model is not loaded; cannot serve predictions right now.",
        )

    request_id = request.state.request_id
    try:
        df = build_feature_frame(features)
        pred_val = float(model.predict(df)[0])
        estimated_usd = round(pred_val * 100_000, 2)
    except Exception as exc:
        logger.error(
            "prediction_failed",
            extra={
                "request_id": request_id,
                "error_type": type(exc).__name__,
                "error": str(exc),
            },
        )
        raise HTTPException(
            status_code=500,
            detail="Prediction failed due to an internal model error.",
        ) from exc

    logger.info(
        "prediction_served",
        extra={
            "request_id": request_id,
            "model_version": MODEL_VERSION,
            "predicted_med_house_val": round(pred_val, 4),
            "estimated_usd": estimated_usd,
        },
    )
    return PredictionResponse(
        predicted_med_house_val=round(pred_val, 4),
        estimated_usd=estimated_usd,
        model_version=MODEL_VERSION,
        request_id=request_id,
    )
