import logging
import os
import json
from pathlib import Path
from datetime import datetime


class JsonFormatter(logging.Formatter):
    def format(self, record):
        log_entry = {
            "timestamp": datetime.fromtimestamp(record.created).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
        }
        if record.exc_info:
            log_entry["exception"] = self.formatException(record.exc_info)
        return json.dumps(log_entry)


def setup_file_logging():
    log_level = os.getenv("LOG_LEVEL", "INFO").upper()
    log_file_path = os.getenv("LOG_FILE_PATH", "/app/logs/app.log")

    log_path = Path(log_file_path)
    log_path.parent.mkdir(parents=True, exist_ok=True)

    file_handler = logging.FileHandler(log_file_path)

    root_std_logger = logging.getLogger()
    root_std_logger.setLevel(getattr(logging, log_level))

    if root_std_logger.handlers:
        root_std_logger.handlers.clear()

    file_handler.setFormatter(JsonFormatter())
    root_std_logger.addHandler(file_handler)

    print(f"File logging configured. Logs will be written to {log_file_path}")
