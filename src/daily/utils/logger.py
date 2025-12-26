"""
Centralized logging configuration.

This module sets up Python's standard logging with proper formatting,
handlers, and levels. All modules should import and use this logger.

Path: src/daily/utils/logger.py
"""

import logging
import sys
from pathlib import Path
from typing import Optional

from daily.config.settings import settings


def setup_logger(
    name: str = "daily",
    level: Optional[str] = None,
    log_file: Optional[Path] = None
) -> logging.Logger:
    """
    Set up and configure a logger instance.

    This creates a properly configured logger with:
    - Console output (colored if possible)
    - Optional file output
    - Structured formatting with timestamps
    - Configurable log levels

    Args:
        name: Logger name (typically module name or "daily")
        level: Log level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_file: Optional file path for logging to disk

    Returns:
        Configured logger instance

    Example:
        >>> logger = setup_logger("daily.tools")
        >>> logger.info("Tool executed successfully")
        2025-12-26 10:30:45 [INFO] daily.tools: Tool executed successfully
    """
    # Get or create logger
    logger = logging.getLogger(name)

    # Only configure if not already configured (avoid duplicate handlers)
    if logger.handlers:
        return logger

    # Set level from config or parameter
    log_level = level or settings.log_level
    logger.setLevel(getattr(logging, log_level.upper()))

    # Create formatters
    # Detailed format with timestamp, level, logger name, and message
    detailed_formatter = logging.Formatter(
        fmt="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )

    # Simple format for console (less clutter)
    simple_formatter = logging.Formatter(
        fmt="[%(levelname)s] %(name)s: %(message)s"
    )

    # Console handler (stdout)
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.DEBUG)
    console_handler.setFormatter(simple_formatter)
    logger.addHandler(console_handler)

    # File handler (if log file specified)
    if log_file or settings.log_file:
        file_path = Path(log_file or settings.log_file)
        file_path.parent.mkdir(parents=True, exist_ok=True)

        file_handler = logging.FileHandler(file_path)
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(detailed_formatter)
        logger.addHandler(file_handler)

    # Don't propagate to root logger (avoid duplicate logs)
    logger.propagate = False

    return logger


def get_logger(name: str) -> logging.Logger:
    """
    Get a logger for a specific module.

    This is the main function modules should use to get a logger.
    It ensures consistent logging configuration across the application.

    Args:
        name: Logger name (typically __name__ from the calling module)

    Returns:
        Configured logger instance

    Example:
        >>> # In any module:
        >>> from daily.utils.logger import get_logger
        >>> logger = get_logger(__name__)
        >>> logger.info("Starting process")
    """
    return setup_logger(name)


# Global logger for the application
# Other modules can import this directly or use get_logger(__name__)
logger = setup_logger("daily")
