"""Logging configuration using structlog."""

import logging
import sys
from typing import Optional

import structlog
from structlog.typing import Processor

from ..config import get_config


def setup_logging(level: Optional[str] = None) -> None:
    """Configure structured logging for the application.

    Args:
        level: Optional log level override. Uses config if not provided.
    """
    config = get_config()
    log_level = level or config.logging.level

    # Configure standard library logging
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=getattr(logging, log_level.upper()),
    )

    # Build processor chain
    processors: list[Processor] = [
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.StackInfoRenderer(),
        structlog.dev.set_exc_info,
    ]

    if config.logging.include_timestamps:
        processors.append(structlog.processors.TimeStamper(fmt="iso"))

    if config.logging.format == "json":
        processors.append(structlog.processors.JSONRenderer())
    else:
        processors.append(structlog.dev.ConsoleRenderer())

    structlog.configure(
        processors=processors,
        wrapper_class=structlog.make_filtering_bound_logger(
            getattr(logging, log_level.upper())
        ),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )


def get_logger(name: str) -> structlog.BoundLogger:
    """Get a logger instance with the given name.

    Args:
        name: Logger name (typically module name).

    Returns:
        Configured bound logger instance.
    """
    return structlog.get_logger(name)
