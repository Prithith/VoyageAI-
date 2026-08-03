"""
Centralized logging configuration using loguru.

Why logging instead of print(): print() can't be filtered by severity,
redirected to a file, or turned off without editing code. A single trip
request triggers 6+ LLM calls across 6 different agent files - when
something goes wrong, print()-debugging across that many files gets messy
fast. Loguru gives us leveled logs (DEBUG/INFO/WARNING/ERROR/SUCCESS)
controlled by one setting (LOG_LEVEL in .env).

Usage in any file: `from utils.logger import logger` then
logger.info(...), logger.debug(...), logger.warning(...), etc.
"""

import sys
from loguru import logger

from config.settings import settings

logger.remove()  # remove loguru's default handler to avoid duplicate output

# Console: respects LOG_LEVEL from .env (DEBUG shows everything, INFO is quieter)
logger.add(
    sys.stderr,
    level=settings.LOG_LEVEL,
    format="<green>{time:HH:mm:ss}</green> | <level>{level: <8}</level> | "
           "<cyan>{name}</cyan> - <level>{message}</level>",
)

# File: always captures DEBUG and above, regardless of console verbosity,
# so you can look back at what happened even if the console was quiet.
# Rotates at 5MB so logs don't grow forever.
logger.add(
    "logs/voyageai.log",
    level="DEBUG",
    rotation="5 MB",
    retention="7 days",
)

__all__ = ["logger"]
