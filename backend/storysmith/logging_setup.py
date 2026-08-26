"""Structured logging. Manuscript text is never written unless debug + explicit flag."""

from __future__ import annotations

import logging
import sys
from logging.handlers import RotatingFileHandler

from storysmith.paths import logs_dir


def configure_logging(debug: bool = False, log_manuscript: bool = False) -> logging.Logger:
    logger = logging.getLogger("storysmith")
    if logger.handlers:
        return logger
    logger.setLevel(logging.DEBUG if debug else logging.INFO)
    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    stream = logging.StreamHandler(sys.stderr)
    stream.setFormatter(formatter)
    logger.addHandler(stream)

    file_handler = RotatingFileHandler(
        logs_dir() / "storysmith.log",
        maxBytes=2_000_000,
        backupCount=5,
        encoding="utf-8",
    )
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    logging.getLogger("storysmith.ollama").setLevel(logging.INFO)
    logging.getLogger("storysmith.db").setLevel(logging.INFO)
    if not log_manuscript:
        logging.getLogger("storysmith.manuscript").setLevel(logging.WARNING)
    return logger


def redact(text: str | None, enabled: bool = False, limit: int = 80) -> str:
    if not text:
        return ""
    if enabled:
        return text if len(text) <= limit else text[:limit] + "…"
    return f"<{len(text)} chars>"
