import logging
from pathlib import Path

from config import BASE_DIR, get_settings


def get_logger(name: str) -> logging.Logger:
    """Create a configured logger shared across app modules."""

    settings = get_settings()
    logs_dir = BASE_DIR / "logs"
    logs_dir.mkdir(parents=True, exist_ok=True)

    logger = logging.getLogger(name)
    if logger.handlers:
        return logger

    logger.setLevel(settings.log_level.upper())
    formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s")

    stream_handler = logging.StreamHandler()
    stream_handler.setLevel(logging.WARNING)
    stream_handler.setFormatter(formatter)
    logger.addHandler(stream_handler)

    file_handler = logging.FileHandler(Path(logs_dir) / "agent.log", encoding="utf-8")
    file_handler.setLevel(settings.log_level.upper())
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    return logger
