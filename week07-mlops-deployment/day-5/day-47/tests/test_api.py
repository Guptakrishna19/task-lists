"""Integration tests for the FastAPI model API using TestClient."""

import importlib

from fastapi.testclient import TestClient


def test_health_endpoint(monkeypatch):
    monkeypatch.setenv("MODEL_VERSION", "ci-test-v1")
    import main as api_module

    importlib.reload(api_module)
    with TestClient(api_module.app, raise_server_exceptions=False) as client:
        res = client.get("/health")
        assert res.status_code == 200
        body = res.json()
        assert body["status"] == "ok"
        assert body["model_loaded"] is True
        assert body["model_version"] == "ci-test-v1"
        assert "X-Request-ID" in res.headers


def test_predict_valid_payload(monkeypatch, sample_payload):
    monkeypatch.setenv("MODEL_VERSION", "ci-test-v1")
    import main as api_module

    importlib.reload(api_module)
    with TestClient(api_module.app, raise_server_exceptions=False) as client:
        res = client.post("/predict", json=sample_payload)
        assert res.status_code == 200
        body = res.json()
        assert body["model_version"] == "ci-test-v1"
        assert 0.1 < body["predicted_med_house_val"] <= 5.5
        assert body["estimated_usd"] == round(body["predicted_med_house_val"] * 100_000, 2) or abs(
            body["estimated_usd"] - body["predicted_med_house_val"] * 100_000
        ) < 10.0


def test_predict_missing_field_returns_422(sample_payload):
    import main as api_module

    importlib.reload(api_module)
    missing = dict(sample_payload)
    del missing["MedInc"]
    with TestClient(api_module.app, raise_server_exceptions=False) as client:
        res = client.post("/predict", json=missing)
        assert res.status_code == 422
        body = res.json()
        assert body["error"] == "Invalid input payload"
        assert "request_id" in body


def test_predict_cross_field_error_returns_422(sample_payload):
    import main as api_module

    importlib.reload(api_module)
    bad = dict(sample_payload, AveRooms=2.0, AveBedrms=2.5)
    with TestClient(api_module.app, raise_server_exceptions=False) as client:
        res = client.post("/predict", json=bad)
        assert res.status_code == 422
        assert "AveBedrms" in res.json()["detail"][0]["msg"]


def test_predict_model_unavailable_returns_503(sample_payload):
    import main as api_module

    importlib.reload(api_module)
    with TestClient(api_module.app, raise_server_exceptions=False) as client:
        api_module.model_state["model"] = None
        res = client.post("/predict", json=sample_payload)
        assert res.status_code == 503
        body = res.json()
        assert body["error"] == "Request failed"
        assert "request_id" in body
