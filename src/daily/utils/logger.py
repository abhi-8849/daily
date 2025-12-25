"""
Logging configuration for the application.

Path: src/daily/utils/logger.py
"""

import logging
import sys
from pathlib import Path

from daily.config.settings import settings


def setup_logger() -> logging.Logger:
    """
    Configure and return application logger.

    Returns:
        Configured logger instance.
    """
    # Create logger
    logger = logging.getLogger("daily")
    logger.setLevel(settings.log_level)

    # Avoid duplicate handlers
    if logger.handlers:
        return logger

    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(settings.log_level)

    # Formatter
    formatter = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )
    console_handler.setFormatter(formatter)

    # Add handler
    logger.addHandler(console_handler)
    logger.propagate = False

    return logger
