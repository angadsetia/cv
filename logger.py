"""utils/logger.py — Centralised logging configuration"""

import logging
import os
import config


def get_logger(name: str) -> logging.Logger:
    """
    Returns a logger for the given module name.
    All loggers share the same root configuration so output is consistent.
    """
    logger = logging.getLogger(name)

    # Only configure handlers once (on the root logger)
    root = logging.getLogger()
    if root.handlers:
        return logger

    os.makedirs(config.LOG_DIR, exist_ok=True)

    formatter = logging.Formatter(
        fmt="%(asctime)s [%(levelname)-8s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)

    # File handler
    log_file = os.path.join(config.LOG_DIR, "financial_analyzer.log")
    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)

    root.setLevel(logging.DEBUG)
    root.addHandler(console_handler)
    root.addHandler(file_handler)

    return logger
