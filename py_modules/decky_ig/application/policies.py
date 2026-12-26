"""Timing policies shared by the application services."""

from datetime import timedelta

MARKET_TTL = timedelta(minutes=10)
RETRY_DELAY = timedelta(seconds=30)
MISS_TTL = timedelta(days=1)
