import functools
import logging
import time
from typing import Callable

logger = logging.getLogger("course_tracker")


def log_command(func: Callable) -> Callable:
    """Логирует вызов и завершение команды."""
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        logger.info("Command: %s args=%r kwargs=%r", func.__name__, args, kwargs)
        try:
            result = func(*args, **kwargs)
            logger.info("Command finished: %s", func.__name__)
            return result
        except Exception:
            logger.exception("Command failed: %s", func.__name__)
            raise
    return wrapper


def timed(func: Callable) -> Callable:
    """Измеряет время выполнения функции."""
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        try:
            return func(*args, **kwargs)
        finally:
            elapsed = time.perf_counter() - start
            logger.debug("%s took %.6f s", func.__name__, elapsed)
    return wrapper