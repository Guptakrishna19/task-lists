"""Retrain the Week 4 California Housing pipeline under the local scikit-learn version.

Why: The committed Week 4 best_model.pkl was pickled with scikit-learn 1.9.0 and
raises TypeError in Tree.__cinit__ when loaded under scikit-learn 1.10.0.
"""

from pathlib import Path
import joblib
import numpy as np
from sklearn.datasets import fetch_california_housing
from sklearn.ensemble import RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.metrics import r2_score, root_mean_squared_error
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

OUT_PATH = Path(__file__).resolve().parent / "model_sklearn110.pkl"


def main() -> None:
    california = fetch_california_housing(as_frame=True)
    df = california.frame.copy()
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
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )

    pipeline = Pipeline(
        [
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
            (
                "regressor",
                RandomForestRegressor(
                    n_estimators=40, max_depth=12, random_state=42, n_jobs=-1
                ),
            ),
        ]
    )
    pipeline.fit(X_train, y_train)
    preds = pipeline.predict(X_test)
    rmse = root_mean_squared_error(y_test, preds)
    r2 = r2_score(y_test, preds)
    joblib.dump(pipeline, OUT_PATH, compress=3)
    size_mb = OUT_PATH.stat().st_size / (1024 * 1024)
    print(f"Saved {OUT_PATH.name} ({size_mb:.2f} MB) | RMSE={rmse:.4f} | R2={r2:.4f} | features={list(X.columns)}")


if __name__ == "__main__":
    main()
