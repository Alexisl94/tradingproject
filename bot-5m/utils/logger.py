"""Logging configuration module."""
import logging
import sys
from utils.config import CFG


def get_logger():
    """Get or create configured logger instance."""
    logger = logging.getLogger("bot")
    if logger.handlers:
        return logger

    logger.setLevel(getattr(logging, CFG["log_level"].upper(), logging.INFO))
    handler = logging.StreamHandler(sys.stdout)
    formatter = logging.Formatter("[%(asctime)s] %(levelname)s: %(message)s")
    handler.setFormatter(formatter)
    logger.addHandler(handler)
    return logger
