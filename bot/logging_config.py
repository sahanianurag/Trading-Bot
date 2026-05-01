"""
Logging configuration for the trading bot.

Writes:
  - INFO+ to stdout (human-readable)
  - DEBUG+ to logs/trading_bot.log (full detail for audit)
"""

import logging
import logging.handlers
import sys
from pathlib import Path


def setup_logging(log_dir: str = "logs", level: str = "DEBUG") -> None:
    log_path = Path(log_dir)
    log_path.mkdir(parents=True, exist_ok=True)

    root = logging.getLogger("trading_bot")
    root.setLevel(logging.DEBUG)

    fmt_detailed = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S",
    )
    fmt_simple = logging.Formatter("%(levelname)-8s %(message)s")

    # --- File handler (rotating, 5 MB × 3 backups) ---
    fh = logging.handlers.RotatingFileHandler(
        log_path / "trading_bot.log",
        maxBytes=5 * 1024 * 1024,
        backupCount=3,
        encoding="utf-8",
    )
    fh.setLevel(logging.DEBUG)
    fh.setFormatter(fmt_detailed)

    # --- Console handler ---
    ch = logging.StreamHandler(sys.stdout)
    ch.setLevel(logging.INFO)
    ch.setFormatter(fmt_simple)

    root.addHandler(fh)
    root.addHandler(ch)
