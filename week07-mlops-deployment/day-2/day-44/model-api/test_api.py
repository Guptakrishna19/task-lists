"""Exercise the hardened FastAPI app and generate sample structured JSON logs."""

import json
from pathlib import Path

from fastapi.testclient import TestClient

import main as api_module


def main() -> None:
    # Truncate log file cleanly without unlinking an open Windows FileHandler
    api_module.LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    for h in api_module.logger.handlers:
        h.flush()
    api_module.LOG_FILE.write_text("", encoding="utf-8")

    sample_payload = {
        "MedInc": 5.2,
        "HouseAge": 24,
        "AveRooms": 6.1,
        "AveBedrms": 1.1,
        "Population": 850,
        "AveOccup": 2.8,
        "Latitude": 37.77,
        "Longitude": -122.42,
    }

    with TestClient(api_module.app, raise_server_exceptions=False) as client:
        # 1. Healthy check
        r = client.get("/health")
        print(f"[GET /health] {r.status_code} -> {r.json()}")

        # 2. Normal prediction
        r = client.post("/predict", json=sample_payload)
        print(f"[POST /predict valid] {r.status_code} -> {r.json()}")

        # 3. Edge Case 1: missing required field
        bad_missing = dict(sample_payload)
        del bad_missing["MedInc"]
        r = client.post("/predict", json=bad_missing)
        print(f"[POST /predict missing field] {r.status_code} -> {r.json()['error']} (fields={len(r.json()['detail'])})")

        # 4. Edge Case 2: out-of-range value (AveOccup <= 0, AveRooms > 15)
        bad_range = dict(sample_payload, AveOccup=0, AveRooms=99)
        r = client.post("/predict", json=bad_range)
        print(f"[POST /predict out of range] {r.status_code} -> {r.json()['error']} (fields={len(r.json()['detail'])})")

        # 5. Edge Case 3: cross-field rule (AveBedrms > AveRooms)
        bad_logic = dict(sample_payload, AveRooms=2.0, AveBedrms=2.5)
        r = client.post("/predict", json=bad_logic)
        print(f"[POST /predict AveBedrms > AveRooms] {r.status_code} -> {r.json()['detail'][0]['msg']}")

        # 6. Edge Case 4: wrong data type
        bad_type = dict(sample_payload, HouseAge="very old")
        r = client.post("/predict", json=bad_type)
        print(f"[POST /predict wrong type] {r.status_code} -> {r.json()['error']}")

        # 7. Edge Case 5: model unavailable (graceful 503, no traceback leaked)
        saved_model = api_module.model_state["model"]
        api_module.model_state["model"] = None
        r = client.post("/predict", json=sample_payload)
        print(f"[POST /predict model unavailable] {r.status_code} -> {r.json()}")
        api_module.model_state["model"] = saved_model

    # Copy clean log snapshot to sample_logs.jsonl
    sample_log = Path(__file__).resolve().parent / "logs" / "sample_logs.jsonl"
    sample_log.write_text(api_module.LOG_FILE.read_text(encoding="utf-8"), encoding="utf-8")
    lines = sample_log.read_text(encoding="utf-8").strip().splitlines()
    print(f"\nCaptured {len(lines)} structured JSON log entries in {sample_log.name}")
    # Quick validity check that every log line parses as JSON
    for line in lines:
        json.loads(line)
    print("All log lines are valid JSON!")


if __name__ == "__main__":
    main()
