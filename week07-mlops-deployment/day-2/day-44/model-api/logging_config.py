"""Structured JSON logging configuration for the FastAPI model service."""

from datetime import datetime, timezone
import json
import logging
from pathlib import Path
from typing import Any, Dict

STANDARD_ATTRS = set(
    logging.LogRecord("", 0, "", 0, "", (), None).__dict__.keys()
)


class JSONFormatter(logging.Formatter):
    """Format log records as single-line JSON objects."""

    def format(self, record: logging.LogRecord) -> str:
        payload: Dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        # Include any extra structured fields passed via logger.info(..., extra={...})
        for key, value in record.__dict__.items():
            if key not in STANDARD_ATTRS and not key.startswith("_"):
                payload[key] = value
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, default=str)


def setup_logging(log_file: Path, level: int = logging.INFO) -> logging.Logger:
    """Configure a structured JSON logger writing to console and log_file."""
    log_file.parent.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger("model_api")
    logger.setLevel(level)
    logger.handlers.clear()
    logger.propagate = False

    formatter = JSONFormatter()

    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    stream_handler = logging.StreamHandler()
    stream_handler.setFormatter(formatter)
    logger.addHandler(stream_handler)

    return logger
