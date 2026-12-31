"""Shared pytest path setup and reusable sample payload fixture."""

import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[4]
API_DIR = REPO_ROOT / "week07-mlops-deployment" / "day-3" / "day-45" / "model-api"

if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))


@pytest.fixture
def sample_payload() -> dict:
    return {
        "MedInc": 5.2,
        "HouseAge": 24.0,
        "AveRooms": 6.1,
        "AveBedrms": 1.1,
        "Population": 850.0,
        "AveOccup": 2.8,
        "Latitude": 37.77,
        "Longitude": -122.42,
    }
