"""Structured logging for Garfield.

Uses Python's built-in logging with structured JSON output.
For production, integrate with CloudWatch Logs.
"""

import logging
import json
from typing import Any


class StructuredLogger:
    """Logger that outputs structured JSON logs."""

    def __init__(self, name: str):
        """Initialize logger.

        Args:
            name: Logger name (typically __name__)
        """
        self.logger = logging.getLogger(name)
        self._configure_handler()

    def _configure_handler(self):
        """Configure log handler if not already configured."""
        if not self.logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter('%(message)s')
            handler.setFormatter(formatter)
            self.logger.addHandler(handler)
            self.logger.setLevel(logging.INFO)

    def _log(self, level: str, event: str, **kwargs: Any):
        """Log structured message.

        Args:
            level: Log level (info, error, warning, debug)
            event: Event name/type
            **kwargs: Additional structured fields
        """
        log_data = {
            "event": event,
            **kwargs
        }
        log_message = json.dumps(log_data)

        if level == "debug":
            self.logger.debug(log_message)
        elif level == "info":
            self.logger.info(log_message)
        elif level == "warning":
            self.logger.warning(log_message)
        elif level == "error":
            self.logger.error(log_message)

    def info(self, event: str, **kwargs: Any):
        """Log info message."""
        self._log("info", event, **kwargs)

    def error(self, event: str, **kwargs: Any):
        """Log error message."""
        self._log("error", event, **kwargs)

    def warning(self, event: str, **kwargs: Any):
        """Log warning message."""
        self._log("warning", event, **kwargs)

    def debug(self, event: str, **kwargs: Any):
        """Log debug message."""
        self._log("debug", event, **kwargs)

    def exception(self, event: str, **kwargs: Any):
        """Log exception with traceback."""
        self.error(event, **kwargs)
        self.logger.exception("Exception details:")


def get_logger(name: str) -> StructuredLogger:
    """Get a structured logger.

    Args:
        name: Logger name (typically __name__)

    Returns:
        StructuredLogger instance
    """
    return StructuredLogger(name)
