"""
Rate limiter for respecting robots.txt crawl delays.

Path: src/daily/utils/rate_limiter.py
"""

import asyncio
import random
from datetime import datetime

from daily.utils.logger import get_logger

logger = get_logger(__name__)

class RateLimiter:
    """
    Async rate limiter with jitter for polite web scraping.

    Enforces minimum delay between requests as per robots.txt.
    Robots.txt Mag requires 1 second crawl delay.

    Attributes:
        min_delay: Minimum seconds between requests
        max_delay: Maximum seconds (adds jitter)
        last_request_time: Timestamp of last request

    Examples:
        >>> limiter = RateLimiter(min_delay=1.0, max_delay=3.0)
        >>> await limiter.wait()  # Waits 1-3 seconds
    """

    def __init__(self, min_delay: float = 1.0, max_delay: float = 3.0):
        """
        Initialize rate limiter.

        Args:
            min_delay: Minimum seconds between requests
            max_delay: Maximum seconds (adds random jitter)

        Raises:
            ValueError: If min_delay > max_delay
        """
        if min_delay > max_delay:
            raise ValueError("min_delay cannot exceed max_delay")

        self.min_delay = min_delay
        self.max_delay = max_delay
        self.last_request_time: datetime | None = None

        logger.debug(
            f"RateLimiter initialized: {min_delay}s - {max_delay}s"
        )

    async def wait(self) -> float:
        """
        Wait appropriate time before next request.

        Calculates delay based on:
        1. Time since last request
        2. Random jitter (min_delay to max_delay)

        Returns:
            Actual wait time in seconds

        Examples:
            >>> limiter = RateLimiter(min_delay=1.0, max_delay=2.0)
            >>> wait_time = await limiter.wait()
            >>> 1.0 <= wait_time <= 2.0
            True
        """
        now = datetime.now()

        # If this is first request, just wait the delay
        if self.last_request_time is None:
            delay = self.min_delay + random.uniform(0, self.max_delay - self.min_delay)
            logger.debug(f"First request, waiting {delay:.2f}s")
            await asyncio.sleep(delay)
            self.last_request_time = now
            return delay

        # Calculate time since last request
        elapsed = (now - self.last_request_time).total_seconds()

        # Calculate required delay with jitter
        required_delay = self.min_delay + random.uniform(0, self.max_delay - self.min_delay)

        # If not enough time passed, wait remaining
        if elapsed < required_delay:
            remaining = required_delay - elapsed
            logger.debug(
                f"Enforcing rate limit: {remaining:.2f}s remaining (elapsed: {elapsed:.2f}s, required: {required_delay:.2f}s)"
            )
            await asyncio.sleep(remaining)
            wait_time = remaining
        else:
            # Already waited long enough
            logger.debug("Rate limit satisfied, no wait needed")
            wait_time = 0.0

        self.last_request_time = datetime.now()
        return wait_time

    def reset(self) -> None:
        """
        Reset rate limiter state.

        Useful when changing domains or after errors.

        Examples:
            >>> limiter.reset()
            >>> limiter.last_request_time is None
            True
        """
        self.last_request_time = None
        logger.debug("Rate limiter reset")
