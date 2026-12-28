"""Pytest verification for the Docker-ready model API (normal, edge, and env vars)."""

import importlib
import sys
from pathlib import Path

from fastapi.testclient import TestClient

API_DIR = Path(__file__).resolve().parent
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

SAMPLE_PAYLOAD = {
    "MedInc": 5.2,
    "HouseAge": 24,
    "AveRooms": 6.1,
    "AveBedrms": 1.1,
    "Population": 850,
    "AveOccup": 2.8,
    "Latitude": 37.77,
    "Longitude": -122.42,
}


def test_health_and_predict_with_env_override(monkeypatch):
    monkeypatch.setenv("MODEL_VERSION", "docker-test-v2")
    monkeypatch.setenv("LOG_LEVEL", "DEBUG")

    import main as api_module

    importlib.reload(api_module)
    with TestClient(api_module.app, raise_server_exceptions=False) as client:
        h = client.get("/health")
        assert h.status_code == 200
        assert h.json()["model_version"] == "docker-test-v2"
        assert "X-Request-ID" in h.headers

        p = client.post("/predict", json=SAMPLE_PAYLOAD)
        assert p.status_code == 200
        body = p.json()
        assert body["model_version"] == "docker-test-v2"
        assert body["estimated_usd"] > 0


def test_validation_and_cross_field_errors():
    import main as api_module

    importlib.reload(api_module)
    with TestClient(api_module.app, raise_server_exceptions=False) as client:
        missing = dict(SAMPLE_PAYLOAD)
        del missing["MedInc"]
        assert client.post("/predict", json=missing).status_code == 422

        bad_logic = dict(SAMPLE_PAYLOAD, AveRooms=2.0, AveBedrms=2.5)
        r = client.post("/predict", json=bad_logic)
        assert r.status_code == 422
        assert "AveBedrms" in r.json()["detail"][0]["msg"]


def test_model_unavailable_returns_503():
    import main as api_module

    importlib.reload(api_module)
    with TestClient(api_module.app, raise_server_exceptions=False) as client:
        api_module.model_state["model"] = None
        r = client.post("/predict", json=SAMPLE_PAYLOAD)
        assert r.status_code == 503
        assert "request_id" in r.json()
