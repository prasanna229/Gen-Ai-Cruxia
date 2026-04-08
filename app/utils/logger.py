"""
AetherFlow — Structured Logging
Rich, color-coded structured logging with context injection.
"""

import logging
import sys
from datetime import datetime
from app.config import get_settings


class AetherFormatter(logging.Formatter):
    """Custom formatter with emoji indicators and structured output."""

    LEVEL_ICONS = {
        "DEBUG": "🔍",
        "INFO": "💡",
        "WARNING": "⚠️",
        "ERROR": "❌",
        "CRITICAL": "🔥",
    }

    COLORS = {
        "DEBUG": "\033[36m",
        "INFO": "\033[32m",
        "WARNING": "\033[33m",
        "ERROR": "\033[31m",
        "CRITICAL": "\033[41m\033[37m",
        "RESET": "\033[0m",
    }

    def format(self, record):
        icon = self.LEVEL_ICONS.get(record.levelname, "📝")
        color = self.COLORS.get(record.levelname, "")
        reset = self.COLORS["RESET"]
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]

        # Include agent context if present
        agent_ctx = getattr(record, "agent", "")
        agent_str = f" [{agent_ctx}]" if agent_ctx else ""

        return (
            f"{color}{icon} {timestamp} "
            f"[{record.levelname:<8}]{agent_str} "
            f"{record.getMessage()}{reset}"
        )


def get_logger(name: str, agent: str = "") -> logging.Logger:
    """
    Create a structured logger for a specific module/agent.

    Args:
        name: Logger name (usually __name__)
        agent: Optional agent identifier for context

    Returns:
        Configured logger instance
    """
    settings = get_settings()
    logger = logging.getLogger(name)

    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(AetherFormatter())
        logger.addHandler(handler)

    logger.setLevel(getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO))

    if agent:
        logger = logging.LoggerAdapter(logger, {"agent": agent})

    return logger
