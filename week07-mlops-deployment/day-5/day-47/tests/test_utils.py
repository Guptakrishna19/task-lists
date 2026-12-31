"""Unit tests for data feature engineering, validation schemas, and JSON logging."""

import json
import logging

import pytest
from logging_config import JSONFormatter
from main import FEATURE_ORDER, HousingFeatures, build_feature_frame
from pydantic import ValidationError


def test_build_feature_frame_columns_and_ratios(sample_payload):
    features = HousingFeatures(**sample_payload)
    df = build_feature_frame(features)

    assert list(df.columns) == FEATURE_ORDER
    assert len(df) == 1
    assert df.loc[0, "RoomsPerHousehold"] == pytest.approx(6.1 / 2.8, rel=1e-6)
    assert df.loc[0, "BedroomsPerRoom"] == pytest.approx(1.1 / 6.1, rel=1e-6)
    assert df.loc[0, "PopPerHousehold"] == pytest.approx(850.0 / 2.8, rel=1e-6)


@pytest.mark.parametrize(
    "overrides",
    [
        {"AveOccup": 0.0},
        {"AveRooms": 99.0},
        {"AveBedrms": 2.5, "AveRooms": 2.0},
        {"Latitude": 10.0},
        {"HouseAge": "not-a-number"},
    ],
)
def test_housing_features_rejects_invalid_inputs(sample_payload, overrides):
    bad = dict(sample_payload, **overrides)
    with pytest.raises(ValidationError):
        HousingFeatures(**bad)


def test_json_formatter_outputs_valid_json_with_extra_fields():
    formatter = JSONFormatter()
    record = logging.LogRecord(
        name="model_api_docker",
        level=logging.INFO,
        pathname="main.py",
        lineno=10,
        msg="prediction_served",
        args=(),
        exc_info=None,
    )
    record.request_id = "req12345"
    record.latency_ms = 12.3

    parsed = json.loads(formatter.format(record))
    assert parsed["level"] == "INFO"
    assert parsed["message"] == "prediction_served"
    assert parsed["request_id"] == "req12345"
    assert parsed["latency_ms"] == 12.3
    assert "timestamp" in parsed
