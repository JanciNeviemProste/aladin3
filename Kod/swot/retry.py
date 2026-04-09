"""
ALADIN3 - Timeout & Retry Decorator

Provides timeout_retry decorator with exponential backoff.
Migrated from SWOT.py lines 208-298.
"""

import os
import threading
import time
import functools
import logging

from swot.config import ENABLE_TIMEOUTS


# FÁZA 7, BOD #4+7: Timeout & Retry Decorator (comprehensive protection)
def timeout_retry(max_attempts: int = 3, timeout_seconds: int = 60,
                  backoff_factor: float = 2.0):
    """
    Decorator for retry with timeout and exponential backoff.

    FÁZA 7, BOD #4+7: Prevents indefinite hangs and implements intelligent retry.

    Features:
    - Cross-platform timeout (threading for Windows, signal for Unix)
    - Exponential backoff with configurable factor
    - Automatic retry on TimeoutError and general exceptions
    - Detailed logging for debugging

    Args:
        max_attempts: Max number of attempts (default: 3)
        timeout_seconds: Timeout for each attempt in seconds (default: 60)
        backoff_factor: Multiplier for exponential backoff (default: 2.0)

    Returns:
        Decorated function with retry logic

    Example:
        @timeout_retry(max_attempts=2, timeout_seconds=30, backoff_factor=1.5)
        def risky_ocr_operation(image):
            return pytesseract.image_to_string(image)
    """
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            if not ENABLE_TIMEOUTS:
                # Timeout disabled - run directly
                return func(*args, **kwargs)

            for attempt in range(1, max_attempts + 1):
                try:
                    # Timeout wrapper using threading (Windows compatible)
                    if os.name == 'nt':  # Windows
                        result = None
                        exception = None

                        def target():
                            nonlocal result, exception
                            try:
                                result = func(*args, **kwargs)
                            except Exception as e:
                                exception = e

                        thread = threading.Thread(target=target)
                        thread.daemon = True
                        thread.start()
                        thread.join(timeout_seconds)

                        if thread.is_alive():
                            logging.warning(f"[TIMEOUT] {func.__name__} exceeded {timeout_seconds}s on attempt {attempt}/{max_attempts}")
                            raise TimeoutError(f"{func.__name__} timeout after {timeout_seconds}s")

                        if exception:
                            raise exception
                        return result
                    else:  # Unix/Linux
                        import signal

                        def timeout_handler(signum, frame):
                            raise TimeoutError(f"{func.__name__} timeout after {timeout_seconds}s")

                        old_handler = signal.signal(signal.SIGALRM, timeout_handler)
                        signal.alarm(timeout_seconds)
                        try:
                            result = func(*args, **kwargs)
                            signal.alarm(0)  # Cancel alarm
                            signal.signal(signal.SIGALRM, old_handler)  # Restore old handler
                            return result
                        except TimeoutError:
                            signal.alarm(0)
                            signal.signal(signal.SIGALRM, old_handler)
                            raise

                except (TimeoutError, Exception) as e:
                    if attempt == max_attempts:
                        logging.error(f"[RETRY FAILED] {func.__name__} failed after {max_attempts} attempts: {e}")
                        raise

                    # Exponential backoff: wait_time = timeout_seconds * backoff_factor^(attempt-1)
                    wait_time = timeout_seconds * (backoff_factor ** (attempt - 1))
                    wait_time = min(wait_time, 300)  # Cap at 5 minutes
                    logging.warning(f"[RETRY {attempt}/{max_attempts}] {func.__name__} failed: {e}. Retrying in {wait_time:.1f}s")
                    time.sleep(wait_time)

        return wrapper
    return decorator
