"""
Automated tests for Day 43 California Housing FastAPI service.
Covers normal requests and edge/error cases.

Run with:
    python test_api.py
"""

from fastapi.testclient import TestClient
from main import app

VALID_HOUSE = {
    "MedInc": 5.0,
    "HouseAge": 25.0,
    "AveRooms": 6.0,
    "AveBedrms": 1.1,
    "Population": 1200.0,
    "AveOccup": 2.8,
    "Latitude": 34.05,
    "Longitude": -118.24,
}


def run_tests():
    with TestClient(app) as client:
        # 1. Health check (verifies startup model loading)
        r = client.get("/health")
        assert r.status_code == 200, r.text
        health = r.json()
        assert health["model_loaded"] is True, health
        print(f"[PASS] GET /health -> {health['status']} (model_loaded=True)")

        # 2. Auto-docs availability
        r = client.get("/docs")
        assert r.status_code == 200, r.text
        print("[PASS] GET /docs -> Swagger UI reachable (200)")

        # 3. Normal prediction
        r = client.post("/predict", json=VALID_HOUSE)
        assert r.status_code == 200, r.text
        data = r.json()
        assert data["predicted_price_usd"] > 0, data
        assert "RoomsPerHousehold" in data["engineered_features"]
        print(f"[PASS] POST /predict (normal) -> ${data['predicted_price_usd']:,.2f} | {data['engineered_features']}")

        # 4. High-income house near $500k cap
        luxury_house = {**VALID_HOUSE, "MedInc": 12.0, "Latitude": 37.77, "Longitude": -122.42}
        r = client.post("/predict", json=luxury_house)
        assert r.status_code == 200, r.text
        data = r.json()
        print(f"[PASS] POST /predict (high income) -> ${data['predicted_price_usd']:,.2f} | note={data['note']}")

        # 5. Edge/Error case: missing required field
        missing_field = {k: v for k, v in VALID_HOUSE.items() if k != "MedInc"}
        r = client.post("/predict", json=missing_field)
        assert r.status_code == 422, r.text
        print("[PASS] POST /predict (missing MedInc) -> 422 Validation Error")

        # 6. Edge/Error case: wrong data type (string instead of float)
        bad_type = {**VALID_HOUSE, "HouseAge": "very old"}
        r = client.post("/predict", json=bad_type)
        assert r.status_code == 422, r.text
        print("[PASS] POST /predict (string HouseAge) -> 422 Validation Error")

        # 7. Edge/Error case: impossible negative value
        negative_income = {**VALID_HOUSE, "MedInc": -3.0}
        r = client.post("/predict", json=negative_income)
        assert r.status_code == 422, r.text
        print("[PASS] POST /predict (negative MedInc) -> 422 Validation Error")

        # 8. Edge/Error case: AveBedrms > AveRooms (custom validator)
        impossible_rooms = {**VALID_HOUSE, "AveRooms": 3.0, "AveBedrms": 5.0}
        r = client.post("/predict", json=impossible_rooms)
        assert r.status_code == 422, r.text
        print("[PASS] POST /predict (AveBedrms > AveRooms) -> 422 Validation Error")

        # 9. Edge/Error case: coordinates outside California
        outside_ca = {**VALID_HOUSE, "Latitude": 40.71, "Longitude": -74.0}
        r = client.post("/predict", json=outside_ca)
        assert r.status_code == 422, r.text
        print("[PASS] POST /predict (coordinates outside CA) -> 422 Validation Error")

    print("\nAll 9 API checks passed!")


if __name__ == "__main__":
    run_tests()
