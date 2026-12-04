"""Console plus rotating-file logging."""
from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler

from core.config import Config


def setup_logging(config: Config) -> None:
    handlers: list[logging.Handler] = [logging.StreamHandler()]
    file_error: OSError | None = None
    try:
        log_dir = config.path("system.log_dir")
        log_dir.mkdir(parents=True, exist_ok=True)
        handlers.append(RotatingFileHandler(
            log_dir / "eman.log",
            maxBytes=config.get("system.log_max_bytes", 2_000_000),
            backupCount=config.get("system.log_backups", 3),
            encoding="utf-8"))
    except OSError as exc:
        file_error = exc
    logging.basicConfig(level=config.get("system.log_level", "INFO"), handlers=handlers, force=True,
                        format="%(asctime)s %(levelname)-7s %(name)s: %(message)s")
    if file_error:
        logging.getLogger(__name__).error("File logging unavailable: %s", file_error)
