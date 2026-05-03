import pytest
from services.rate_limiter import RateLimiter


def test_allows_within_limit():
    limiter = RateLimiter()
    # Monkey-patch limit for test
    from config import settings
    original = settings.rate_limit_rpm
    settings.rate_limit_rpm = 5

    for _ in range(5):
        assert limiter.is_allowed(999) is True

    assert limiter.is_allowed(999) is False
    settings.rate_limit_rpm = original


def test_different_users_independent():
    limiter = RateLimiter()
    from config import settings
    original = settings.rate_limit_rpm
    settings.rate_limit_rpm = 2

    assert limiter.is_allowed(1) is True
    assert limiter.is_allowed(1) is True
    assert limiter.is_allowed(1) is False  # user 1 blocked

    assert limiter.is_allowed(2) is True  # user 2 not affected
    settings.rate_limit_rpm = original
