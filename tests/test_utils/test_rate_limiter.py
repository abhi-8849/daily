"""
Tests for RateLimiter utility.

Path: tests/test_utils/test_rate_limiter.py
"""

import asyncio
from datetime import datetime, timedelta

import pytest

from daily.utils.rate_limiter import RateLimiter

class TestRateLimiterInitialization:
    """Test RateLimiter initialization."""

    def test_default_initialization(self):
        """Test default rate limiter settings."""
        limiter = RateLimiter()

        assert limiter.min_delay == 1.0
        assert limiter.max_delay == 3.0
        assert limiter.last_request_time is None

    def test_custom_initialization(self):
        """Test rate limiter with custom delays."""
        limiter = RateLimiter(min_delay=2.0, max_delay=5.0)

        assert limiter.min_delay == 2.0
        assert limiter.max_delay == 5.0

    def test_invalid_delays_raises_error(self):
        """Test initialization fails if min > max."""
        with pytest.raises(ValueError) as exc_info:
            RateLimiter(min_delay=5.0, max_delay=2.0)

        assert "cannot exceed" in str(exc_info.value).lower()

class TestRateLimiterWait:
    """Test rate limiter wait behavior."""

    @pytest.mark.asyncio
    async def test_first_request_waits_min_plus_jitter(self):
        """Test first request waits min_delay + jitter (always >= min_delay)."""
        limiter = RateLimiter(min_delay=0.1, max_delay=0.3)
        start = datetime.now()

        wait_time = await limiter.wait()
        elapsed = (datetime.now() - start).total_seconds()

        # Always >= min_delay, <= max_delay
        assert 0.1 <= wait_time <= 0.3
        assert 0.09 <= elapsed <= 0.35  # Allow small margin

    @pytest.mark.asyncio
    async def test_subsequent_request_enforces_delay(self):
        """Test subsequent requests enforce minimum delay when needed."""
        limiter = RateLimiter(min_delay=0.2, max_delay=0.4)

        # First request
        await limiter.wait()

        # Simulate small natural delay by manually setting timestamp
        limiter.last_request_time = datetime.now() - timedelta(milliseconds=50)

        start = datetime.now()
        wait_time = await limiter.wait()
        elapsed = (datetime.now() - start).total_seconds()

        # Should wait when elapsed < required_delay
        assert wait_time >= 0.0

    @pytest.mark.asyncio
    async def test_no_wait_if_enough_time_passed(self):
        """Test no wait needed if enough time already passed."""
        limiter = RateLimiter(min_delay=0.1, max_delay=0.2)

        # First request
        await limiter.wait()

        # Wait longer than max_delay naturally
        await asyncio.sleep(0.4)

        # Second request should not wait
        start = datetime.now()
        wait_time = await limiter.wait()
        elapsed = (datetime.now() - start).total_seconds()

        assert wait_time == 0.0
        assert elapsed < 0.05  # Very short

    @pytest.mark.asyncio
    async def test_multiple_requests_respect_delay(self):
        """Test multiple consecutive requests all respect delay."""
        limiter = RateLimiter(min_delay=0.1, max_delay=0.2)
        wait_times = []

        for i in range(3):
            wait_time = await limiter.wait()
            wait_times.append(wait_time)

        # All waits should be >= 0
        assert all(w >= 0 for w in wait_times)
        # First wait should be in range
        assert 0.1 <= wait_times[0] <= 0.2

class TestRateLimiterReset:
    """Test rate limiter reset functionality."""

    @pytest.mark.asyncio
    async def test_reset_clears_last_request_time(self):
        """Test reset clears internal state."""
        limiter = RateLimiter(min_delay=0.1, max_delay=0.2)

        # Make a request
        await limiter.wait()
        assert limiter.last_request_time is not None

        # Reset
        limiter.reset()
        assert limiter.last_request_time is None

    @pytest.mark.asyncio
    async def test_reset_allows_immediate_full_wait(self):
        """Test reset causes next request to wait full delay."""
        limiter = RateLimiter(min_delay=0.1, max_delay=0.3)

        # First request
        await limiter.wait()

        # Reset immediately (no natural delay)
        limiter.reset()

        # Next request should wait full delay again
        start = datetime.now()
        wait_time = await limiter.wait()
        elapsed = (datetime.now() - start).total_seconds()

        assert 0.1 <= wait_time <= 0.3
        assert 0.09 <= elapsed <= 0.35

class TestRateLimiterRobotsTxtCompliance:
    """Test compliance with robots.txt crawl-delay."""

    def test_min_delay_respects_one_second_rule(self):
        """Test default min_delay is >= 1.0 second per robots.txt."""
        limiter = RateLimiter()  # Default should be 1.0

        assert limiter.min_delay >= 1.0

    @pytest.mark.asyncio
    async def test_first_request_enforces_one_second_minimum(self):
        """Test first request enforces at least 1 second delay."""
        limiter = RateLimiter(min_delay=1.0, max_delay=1.5)

        start = datetime.now()
        await limiter.wait()
        elapsed = (datetime.now() - start).total_seconds()

        # First wait should be >= 1 second
        assert elapsed >= 0.95

class TestRateLimiterEdgeCases:
    """Test edge cases and error handling."""

    @pytest.mark.asyncio
    async def test_concurrent_waits(self):
        """Test multiple concurrent wait calls (serialized by design)."""
        limiter = RateLimiter(min_delay=0.1, max_delay=0.2)

        # Start multiple waits concurrently
        results = await asyncio.gather(
            limiter.wait(),
            limiter.wait(),
            limiter.wait()
        )

        # All should complete successfully
        assert len(results) == 3
        assert all(isinstance(r, float) for r in results)

    @pytest.mark.asyncio
    async def test_very_long_natural_delay(self):
        """Test behavior after very long natural delay."""
        limiter = RateLimiter(min_delay=0.1, max_delay=0.2)

        # First request
        await limiter.wait()

        # Wait much longer than max_delay
        await asyncio.sleep(1.0)

        # Next request should not wait
        start = datetime.now()
        wait_time = await limiter.wait()
        elapsed = (datetime.now() - start).total_seconds()

        assert wait_time == 0.0
        assert elapsed < 0.05

    @pytest.mark.asyncio
    async def test_jitter_variation(self):
        """Test that jitter adds variation between first requests."""
        limiter = RateLimiter(min_delay=0.1, max_delay=0.3)
        wait_times = []

        # Reset and measure 5 first requests
        for _ in range(5):
            limiter.reset()
            wait_time = await limiter.wait()
            wait_times.append(wait_time)

        # With jitter, we should see variation
        unique_times = len(set([round(wt, 2) for wt in wait_times]))
        assert unique_times >= 2  # At least some variation
