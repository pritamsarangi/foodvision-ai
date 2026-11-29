import pytest
from app.core.rate_limit import _in_memory_limiter
from app.services.cache_service import cache_service


@pytest.fixture(autouse=True)
def reset_rate_limits():
    """
    Resets in-memory rate limiting windows and cache between tests for clean test isolation.
    """
    _in_memory_limiter._windows.clear()
    cache_service._in_memory.clear()
    yield
    _in_memory_limiter._windows.clear()
    cache_service._in_memory.clear()