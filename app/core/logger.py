"""Logging utilities for Shiy."""

from __future__ import annotations

import logging
import queue
import sys
from logging.handlers import QueueHandler, QueueListener
from typing import Optional


class _AnsiColorFormatter(logging.Formatter):
    """A minimal ANSI color formatter for console output."""

    COLORS = {
        "DEBUG": "\x1b[36m",  # cyan
        "INFO": "\x1b[32m",  # green
        "WARNING": "\x1b[33m",  # yellow
        "ERROR": "\x1b[31m",  # red
        "CRITICAL": "\x1b[41m",  # red background
    }
    RESET = "\x1b[0m"

    def format(self, record: logging.LogRecord) -> str:
        """Format log record and apply ANSI color based on level."""

        base = super().format(record)
        color = self.COLORS.get(record.levelname, "")
        if not color:
            return base
        return f"{color}{base}{self.RESET}"


_listener: Optional[QueueListener] = None


def setup_logging(level: int = logging.DEBUG) -> None:
    """Configure process-wide logging with a non-blocking queue and colored console output."""

    global _listener
    if _listener is not None:
        return

    log_queue: "queue.Queue[logging.LogRecord]" = queue.Queue(-1)
    queue_handler = QueueHandler(log_queue)

    console_handler = logging.StreamHandler(stream=sys.stdout)
    console_handler.setLevel(level)
    console_handler.setFormatter(
        _AnsiColorFormatter(
            fmt="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
    )

    root = logging.getLogger()
    root.setLevel(level)
    root.handlers.clear()
    root.addHandler(queue_handler)

    _listener = QueueListener(log_queue, console_handler, respect_handler_level=True)
    _listener.start()


def get_logger(name: str) -> logging.Logger:
    """Get a named logger for the application."""

    return logging.getLogger(name)


