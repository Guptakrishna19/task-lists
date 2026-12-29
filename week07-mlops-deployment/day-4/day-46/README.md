# MLflow Experiment Tracking — California Housing (Day 46)

Tracks and compares **6 regression runs** across `Ridge`, `RandomForest`, and `HistGradientBoosting` using **MLflow `3.19.0`**, with all tracking data stored inside gitignored `mlruns/`.

## Files
- `tracking.py` — Trains 6 configs, logs params, metrics (`rmse`, `mae`, `r2`, `train_time_s`), tags, residual plots (`plots/`), and JSON reports (`reports/`) to MLflow.
- `exercise.ipynb` — Queries runs back via `mlflow.search_runs()`, inspects logged artifacts, displays `runs_comparison.png`, and checks edge-case config validation.
- `runs_comparison.png` — Side-by-side RMSE and R² comparison across all 6 runs.
- `runs_summary.json` — Exported summary table of all 6 logged runs.
- `mlruns/` — Local MLflow SQLite backend + artifact store (**gitignored**).

## Leaderboard (6 Logged Runs, Sorted by RMSE)

| Run Name | Model Type | RMSE | MAE | R² | Train Time |
|---|---|---:|---:|---:|---:|
| **`hgb_120_lr008`** | **`HistGradientBoosting`** | **`0.4609`** | **`0.3071`** | **`0.8415`** | **`0.347s`** |
| `rf_60_d16` | `RandomForest` | `0.5078` | `0.3286` | `0.8076` | `0.578s` |
| `rf_40_d12` | `RandomForest` | `0.5256` | `0.3478` | `0.7939` | `0.364s` |
| `rf_20_d8` | `RandomForest` | `0.5774` | `0.3991` | `0.7512` | `0.164s` |
| `ridge_alpha_1` | `Ridge` | `0.6600` | `0.4739` | `0.6750` | `0.057s` |
| `ridge_alpha_10` | `Ridge` | `0.6601` | `0.4739` | `0.6749` | `0.017s` |

## How to Run
From `C:\Users\NFSL\Desktop\task-lists`:

### 1. Log / re-run all 6 experiments
```powershell
.\.venv\Scripts\python.exe week07-mlops-deployment\day-4\day-46\tracking.py
```

### 2. Launch the MLflow UI to compare runs
```powershell
cd week07-mlops-deployment\day-4\day-46
..\..\..\.venv\Scripts\python.exe -m mlflow ui --backend-store-uri sqlite:///mlruns/mlflow.db --port 5001 --workers 1
```
Open **`http://127.0.0.1:5001`**, select experiment **`california-housing-day46`**, and take a screenshot of the run comparison table to save here as `mlflow_ui.png` (optional for your PR).

## MLflow UI Screenshot (6 Logged Runs)
![MLflow UI Runs Table](mlflow_ui.png)

## Comparison Chart
![MLflow Runs Comparison](runs_comparison.png)
