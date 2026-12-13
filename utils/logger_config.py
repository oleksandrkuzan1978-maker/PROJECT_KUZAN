"""
Configure application logging.

This module creates handlers for informational, debug
and error messages, formats log records and provides
a decorator for logging function calls.
"""
from typing import Callable, Any
from functools import wraps
import logging
import os
import sys

from colorlog import ColoredFormatter  # Configure console log colors

logger = logging.getLogger(__name__)


# Reusable handler filter
class ExactLevelFilter(logging.Filter):
    """Allow only records at the specified level."""

    def __init__(self, level: int) -> None:
        super().__init__()
        self.level = level

    def filter(self, record: logging.LogRecord) -> bool:
        """Return True if the record level matches exactly."""
        return record.levelno == self.level


def setup_logging() -> None:
    """
    Configure application logging.

    Create file and console handlers,
    assign the corresponding formatters and register the handlers
    using logging.basicConfig().

    Returns:
        None
    """

    # Build portable log file paths
    base_dir = os.path.dirname(
        os.path.dirname(os.path.abspath(__file__)))  # __file__ refers to logger_config.py

    log_dir = os.path.join(base_dir, "logs")
    os.makedirs(log_dir, exist_ok=True)

    debug_log = os.path.join(log_dir, "debug.log")
    info_log = os.path.join(log_dir, "info.log")
    error_log = os.path.join(log_dir, "errors.log")

    # Create file handlers
    debug_handler = logging.FileHandler(
        debug_log,
        mode="w",
        encoding="utf-8",
    )

    info_handler = logging.FileHandler(
        info_log,
        mode="w",
        encoding="utf-8"
    )
    error_handler = logging.FileHandler(
        error_log,
        mode="w",  # Overwrite errors.log
        encoding="utf-8"
    )
    # -//- Console handlers
    #
    console_handler = logging.StreamHandler(sys.stdout)

    # Define log message formats
    # File output
    file_formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(name)s | module: %(filename)s | line № %(lineno)d: | %(message)s")
    # Console output
    console_formatter = ColoredFormatter(
        "%(log_color)s%(asctime)s | %(levelname)s | %(name)s | module: %(filename)s | line № %(lineno)d: | %(message)s",
        log_colors={
            "DEBUG": "green",
            "INFO": "cyan",
            "WARNING": "yellow",
            "ERROR": "red",
            "CRITICAL": "red"
        }
    )
    # Set levels
    debug_handler.setLevel(logging.DEBUG)
    info_handler.setLevel(logging.INFO)
    error_handler.setLevel(logging.ERROR)
    console_handler.setLevel(logging.DEBUG)

    # Add reusable filters
    debug_handler.addFilter(ExactLevelFilter(logging.DEBUG))
    info_handler.addFilter(ExactLevelFilter(logging.INFO))

    # Assign formatters to handlers:
    # "Format messages written to a file using file_formatter"
    debug_handler.setFormatter(file_formatter)
    info_handler.setFormatter(file_formatter)
    error_handler.setFormatter(file_formatter)
    console_handler.setFormatter(console_formatter)

    # Configure the root logger implicitly
    logging.basicConfig(
        level=logging.DEBUG,
        handlers=[  # Send log messages to both files and the terminal
            debug_handler,
            info_handler,
            error_handler
            # , console_handler
        ], force=True,
    )


# Decorator that writes to info.log
# each function call with its arguments and result.

def funclog(func: Callable) -> Callable:
    """
       Log a function call and successful completion.

       The decorator lets exceptions propagate. If a call fails
       it does not log a success message.

       Args:
           func: Function to decorate.

       Returns:
           Wrapper preserving the original function metadata.
       """

    @wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        logger.debug(
            "Calling function %s",
            func.__name__,
        )

        result = func(*args, **kwargs)

        logger.debug(
            "Function completed: %s",
            func.__name__,
        )

        return result

    return wrapper
