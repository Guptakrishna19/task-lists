# Testing & CI/CD (Day 47)

[![CI](https://github.com/Guptakrishna19/task-lists/actions/workflows/ci.yml/badge.svg)](https://github.com/Guptakrishna19/task-lists/actions/workflows/ci.yml)

Automated **linting (`ruff`)** and **testing (`pytest`)** wired up with **GitHub Actions** (`.github/workflows/ci.yml`) on every push and pull request targeting `dev` or `main`.

## Files
- `.github/workflows/ci.yml` — GitHub Actions workflow (`ubuntu-latest`, Python `3.12`, pip caching, `ruff check`, `pytest -v`).
- `tests/conftest.py` — Shared `sample_payload` fixture and path setup reusing Day 45's `model-api/`.
- `tests/test_utils.py` — Unit tests for `build_feature_frame()`, `HousingFeatures` validation (5 invalid cases), and `JSONFormatter`.
- `tests/test_api.py` — `TestClient` integration tests for `/health`, valid `/predict`, missing field (`422`), cross-field rule (`422`), and missing model (`503`).
- `exercise.ipynb` — Executed walkthrough running `ruff` and `pytest` with summary notes and reflection.

## Run Locally (Exact Same Commands as CI)
From `C:\Users\NFSL\Desktop\task-lists`:
```powershell
.\.venv\Scripts\python.exe -m ruff check week07-mlops-deployment/day-3/day-45/model-api/main.py week07-mlops-deployment/day-3/day-45/model-api/logging_config.py week07-mlops-deployment/day-3/day-45/model-api/test_container_app.py week07-mlops-deployment/day-5/day-47/tests/

.\.venv\Scripts\python.exe -m pytest -v week07-mlops-deployment/day-5/day-47/tests/
```

## Verified Local Results
- **`ruff check`:** `All checks passed!` (fixed 16 style/modernization warnings across `main.py`, `logging_config.py`, and `tests/`).
- **`pytest -v`:** **`12 passed in 3.18s`** (`5` API integration tests + `7` unit/parametrized tests).

*(Once `feat/day47` is pushed to GitHub and merged into `dev`, the badge above will automatically turn green!)*

## Reflection
- **What worked well:** Testing against the real Day 45 `model-api/` kept CI lightweight (no `torch`/`transformers`/`mlflow` needed) so GitHub Actions stays fast and reliable.
- **Real catch from `ruff`:** Running the linter caught deprecated `typing.Dict`/`List`/`Optional` annotations, unsorted imports, and one intentional blind `except Exception` in `lifespan` (annotated with `# noqa: BLE001`).
- **Next steps:** Add code coverage reporting (`pytest-cov`) and consider building the Docker image as a CI check.
