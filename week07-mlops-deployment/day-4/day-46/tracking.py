"""MLflow experiment tracking across 6 California Housing regression runs (Day 46)."""

import json
from pathlib import Path
import time
from typing import Any, Dict, List

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import mlflow
import numpy as np
import pandas as pd
from sklearn.datasets import fetch_california_housing
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

BASE_DIR = Path(__file__).resolve().parent
MLRUNS_DIR = BASE_DIR / "mlruns"
ARTIFACT_TMP_DIR = MLRUNS_DIR / "_tmp_artifacts"
EXPERIMENT_NAME = "california-housing-day46"
RANDOM_STATE = 42
TEST_SIZE = 0.2


def configure_mlflow() -> str:
    """Point MLflow to a local SQLite backend inside gitignored mlruns/."""
    MLRUNS_DIR.mkdir(parents=True, exist_ok=True)
    ARTIFACT_TMP_DIR.mkdir(parents=True, exist_ok=True)
    db_path = (MLRUNS_DIR / "mlflow.db").resolve()
    tracking_uri = f"sqlite:///{db_path.as_posix()}"
    mlflow.set_tracking_uri(tracking_uri)

    artifact_root = (MLRUNS_DIR / "artifacts").resolve().as_uri()
    existing = mlflow.get_experiment_by_name(EXPERIMENT_NAME)
    if existing is None:
        mlflow.create_experiment(EXPERIMENT_NAME, artifact_location=artifact_root)
    mlflow.set_experiment(EXPERIMENT_NAME)
    return tracking_uri


def validate_run_config(config: Dict[str, Any], test_size: float = TEST_SIZE) -> None:
    """Validate run settings before logging to MLflow."""
    if not (0.05 <= float(test_size) <= 0.5):
        raise ValueError(f"test_size must be in [0.05, 0.5], got {test_size}.")
    if "name" not in config or not str(config["name"]).strip():
        raise ValueError("Run config must include a non-empty 'name'.")
    if "params" not in config or not isinstance(config["params"], dict):
        raise ValueError("Run config must include a 'params' dictionary.")
    if "alpha" in config["params"] and config["params"]["alpha"] < 0:
        raise ValueError(f"Ridge alpha must be non-negative, got {config['params']['alpha']}.")


def load_data(test_size: float = TEST_SIZE, random_state: int = RANDOM_STATE):
    """Load California Housing with the same cleaning & feature engineering as Days 44-45."""
    df = fetch_california_housing(as_frame=True).frame.copy()
    df_clean = df[
        (df["AveRooms"] < 15)
        & (df["AveOccup"] < 6)
        & (df["AveBedrms"] < 3)
        & (df["Population"] < 10000)
    ].copy()
    df_clean["RoomsPerHousehold"] = df_clean["AveRooms"] / df_clean["AveOccup"]
    df_clean["BedroomsPerRoom"] = df_clean["AveBedrms"] / df_clean["AveRooms"]
    df_clean["PopPerHousehold"] = df_clean["Population"] / df_clean["AveOccup"]

    X = df_clean.drop(columns=["MedHouseVal"])
    y = df_clean["MedHouseVal"]
    return train_test_split(X, y, test_size=test_size, random_state=random_state)


def build_estimator(model_type: str, params: Dict[str, Any]):
    if model_type == "Ridge":
        reg = Ridge(**params)
    elif model_type == "RandomForest":
        reg = RandomForestRegressor(random_state=RANDOM_STATE, n_jobs=-1, **params)
    elif model_type == "HistGradientBoosting":
        reg = HistGradientBoostingRegressor(random_state=RANDOM_STATE, **params)
    else:
        raise ValueError(f"Unsupported model_type: {model_type}")

    return Pipeline(
        [
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
            ("regressor", reg),
        ]
    )


def save_residual_plot(y_true, y_pred, run_name: str, out_path: Path) -> None:
    residuals = np.asarray(y_true) - np.asarray(y_pred)
    fig, ax = plt.subplots(figsize=(6.5, 4))
    ax.scatter(y_pred, residuals, alpha=0.25, s=10)
    ax.axhline(0.0, color="red", linestyle="--", linewidth=1.2)
    ax.set_title(f"Residuals — {run_name}")
    ax.set_xlabel("Predicted MedHouseVal")
    ax.set_ylabel("Residual (True - Pred)")
    ax.grid(True, alpha=0.25)
    plt.tight_layout()
    plt.savefig(out_path, dpi=120)
    plt.close(fig)


def get_run_configs() -> List[Dict[str, Any]]:
    return [
        {"name": "ridge_alpha_1", "model_type": "Ridge", "params": {"alpha": 1.0}},
        {"name": "ridge_alpha_10", "model_type": "Ridge", "params": {"alpha": 10.0}},
        {
            "name": "rf_20_d8",
            "model_type": "RandomForest",
            "params": {"n_estimators": 20, "max_depth": 8},
        },
        {
            "name": "rf_40_d12",
            "model_type": "RandomForest",
            "params": {"n_estimators": 40, "max_depth": 12},
        },
        {
            "name": "rf_60_d16",
            "model_type": "RandomForest",
            "params": {"n_estimators": 60, "max_depth": 16},
        },
        {
            "name": "hgb_120_lr008",
            "model_type": "HistGradientBoosting",
            "params": {"max_iter": 120, "learning_rate": 0.08, "max_depth": 8},
        },
    ]


def save_comparison_chart(summary_df: pd.DataFrame, out_path: Path) -> None:
    df_sorted = summary_df.sort_values("rmse", ascending=True)
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))

    axes[0].barh(df_sorted["run_name"], df_sorted["rmse"], color="#4C78A8")
    axes[0].set_title("RMSE by Run (lower is better)")
    axes[0].set_xlabel("RMSE")
    axes[0].invert_yaxis()
    axes[0].grid(axis="x", alpha=0.3)

    axes[1].barh(df_sorted["run_name"], df_sorted["r2"], color="#54A24B")
    axes[1].set_title("R² by Run (higher is better)")
    axes[1].set_xlabel("R² Score")
    axes[1].set_xlim(0.5, 0.9)
    axes[1].invert_yaxis()
    axes[1].grid(axis="x", alpha=0.3)

    plt.tight_layout()
    plt.savefig(out_path, dpi=150)
    plt.close(fig)


def main() -> None:
    tracking_uri = configure_mlflow()
    print(f"MLflow tracking URI: {tracking_uri}")
    X_train, X_test, y_train, y_test = load_data()
    print(f"Train shape: {X_train.shape} | Test shape: {X_test.shape}\n")

    configs = get_run_configs()
    rows: List[Dict[str, Any]] = []

    for cfg in configs:
        validate_run_config(cfg, test_size=TEST_SIZE)
        run_name = cfg["name"]
        model_type = cfg["model_type"]
        params = cfg["params"]

        with mlflow.start_run(run_name=run_name) as run:
            mlflow.set_tags({"stage": "day46-experiment", "dataset": "california_housing"})
            mlflow.log_params(
                {
                    "model_type": model_type,
                    "test_size": TEST_SIZE,
                    "random_state": RANDOM_STATE,
                    **params,
                }
            )

            pipeline = build_estimator(model_type, params)
            t0 = time.perf_counter()
            pipeline.fit(X_train, y_train)
            train_time_s = round(time.perf_counter() - t0, 3)

            preds = pipeline.predict(X_test)
            rmse = float(root_mean_squared_error(y_test, preds))
            mae = float(mean_absolute_error(y_test, preds))
            r2 = float(r2_score(y_test, preds))

            mlflow.log_metrics(
                {
                    "rmse": round(rmse, 4),
                    "mae": round(mae, 4),
                    "r2": round(r2, 4),
                    "train_time_s": train_time_s,
                }
            )

            # Save and log residual plot artifact
            plot_path = ARTIFACT_TMP_DIR / f"residuals_{run_name}.png"
            save_residual_plot(y_test, preds, run_name, plot_path)
            mlflow.log_artifact(str(plot_path), artifact_path="plots")

            meta_path = ARTIFACT_TMP_DIR / f"metrics_{run_name}.json"
            meta = {
                "run_name": run_name,
                "run_id": run.info.run_id,
                "model_type": model_type,
                "params": params,
                "rmse": round(rmse, 4),
                "mae": round(mae, 4),
                "r2": round(r2, 4),
                "train_time_s": train_time_s,
            }
            meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
            mlflow.log_artifact(str(meta_path), artifact_path="reports")

            rows.append(meta)
            print(
                f"Logged {run_name:15s} | RMSE={rmse:.4f} | MAE={mae:.4f} | "
                f"R2={r2:.4f} | {train_time_s:.2f}s"
            )

    summary_df = pd.DataFrame(rows).sort_values("rmse", ascending=True)
    print("\n=== Leaderboard (sorted by RMSE) ===")
    print(
        summary_df[["run_name", "model_type", "rmse", "mae", "r2", "train_time_s"]].to_string(
            index=False
        )
    )

    save_comparison_chart(summary_df, BASE_DIR / "runs_comparison.png")
    (BASE_DIR / "runs_summary.json").write_text(
        json.dumps(rows, indent=2), encoding="utf-8"
    )
    print(f"\nBest run: {summary_df.iloc[0]['run_name']} (RMSE={summary_df.iloc[0]['rmse']:.4f}, R2={summary_df.iloc[0]['r2']:.4f})")
    print("Saved runs_comparison.png and runs_summary.json")


if __name__ == "__main__":
    main()
