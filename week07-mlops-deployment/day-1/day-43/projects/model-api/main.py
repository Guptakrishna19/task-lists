"""
Day 43 — Model Serving API (California Housing Predictor)

Wraps the Week 4 Day 28 scikit-learn Pipeline (best_model.pkl) in a FastAPI
REST service with Pydantic validation, startup loading, and auto-generated docs.

Run with:
    uvicorn main:app --reload
Open auto-docs at:
    http://127.0.0.1:8000/docs
"""

from contextlib import asynccontextmanager
from pathlib import Path
import pickle
from typing import Optional

import pandas as pd
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, Field, model_validator

# Locate Week 4 Day 28 saved Pipeline relative to this file
REPO_ROOT = Path(__file__).resolve().parents[5]
MODEL_PATH = REPO_ROOT / "week04-machine-learning" / "day-7" / "day-28" / "best_model.pkl"

EXPECTED_FEATURES = [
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


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Load the serialized Pipeline once at server startup and free it on shutdown."""
    if not MODEL_PATH.exists():
        app.state.model = None
        app.state.load_error = f"Model file not found at: {MODEL_PATH}"
    else:
        try:
            with open(MODEL_PATH, "rb") as f:
                app.state.model = pickle.load(f)
            app.state.load_error = None
        except Exception as exc:
            app.state.model = None
            app.state.load_error = f"Failed to load model: {exc}"
    yield
    app.state.model = None


app = FastAPI(
    title="California Housing Price API",
    description="Serves the Week 4 Day 28 Random Forest Pipeline via a /predict endpoint.",
    version="1.0.0",
    lifespan=lifespan,
)


class HousingFeatures(BaseModel):
    """Input schema matching the 8 raw California Housing block-group features."""

    MedInc: float = Field(..., gt=0, description="Median income in block group (tens of thousands USD)", examples=[5.0])
    HouseAge: float = Field(..., ge=0, le=100, description="Median house age in years", examples=[25.0])
    AveRooms: float = Field(..., gt=0, description="Average number of rooms per household", examples=[6.0])
    AveBedrms: float = Field(..., gt=0, description="Average number of bedrooms per household", examples=[1.1])
    Population: float = Field(..., gt=0, description="Block group population", examples=[1200.0])
    AveOccup: float = Field(..., gt=0, description="Average number of household members", examples=[2.8])
    Latitude: float = Field(..., ge=32.0, le=42.5, description="Block group latitude (California)", examples=[34.05])
    Longitude: float = Field(..., ge=-125.0, le=-114.0, description="Block group longitude (California)", examples=[-118.24])

    @model_validator(mode="after")
    def bedrooms_cannot_exceed_rooms(self):
        if self.AveBedrms > self.AveRooms:
            raise ValueError("AveBedrms cannot be greater than AveRooms.")
        return self


class PredictionResponse(BaseModel):
    """Output schema returned by /predict."""

    predicted_med_house_val: float = Field(..., description="Predicted value in dataset units (1.0 = $100,000)")
    predicted_price_usd: float = Field(..., description="Predicted median house value in USD")
    engineered_features: dict[str, float]
    model_name: str
    note: Optional[str] = None


def build_feature_frame(features: HousingFeatures) -> tuple[pd.DataFrame, dict[str, float]]:
    """Compute the same engineered features used during Week 4 training."""
    engineered = {
        "RoomsPerHousehold": round(features.AveRooms / features.AveOccup, 4),
        "BedroomsPerRoom": round(features.AveBedrms / features.AveRooms, 4),
        "PopPerHousehold": round(features.Population / features.AveOccup, 4),
    }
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
    df = pd.DataFrame([row], columns=EXPECTED_FEATURES)
    return df, engineered


@app.get("/")
def root():
    return {
        "message": "California Housing Price API is running.",
        "docs_url": "/docs",
        "health_url": "/health",
        "predict_url": "/predict",
    }


@app.get("/health")
def health(request: Request):
    model_loaded = request.app.state.model is not None
    return {
        "status": "ok" if model_loaded else "degraded",
        "model_loaded": model_loaded,
        "model_path": str(MODEL_PATH),
        "error": request.app.state.load_error,
    }


@app.post("/predict", response_model=PredictionResponse)
def predict(features: HousingFeatures, request: Request):
    model = request.app.state.model
    if model is None:
        raise HTTPException(
            status_code=503,
            detail=request.app.state.load_error or "Model is not loaded.",
        )

    input_df, engineered = build_feature_frame(features)
    pred = float(model.predict(input_df)[0])
    price_usd = round(pred * 100_000, 2)

    note = None
    if pred >= 4.9:
        note = "Prediction is near the dataset's $500,000 target cap (5.0)."

    return PredictionResponse(
        predicted_med_house_val=round(pred, 4),
        predicted_price_usd=price_usd,
        engineered_features=engineered,
        model_name="day-28/best_model.pkl (RandomForestRegressor Pipeline)",
        note=note,
    )
