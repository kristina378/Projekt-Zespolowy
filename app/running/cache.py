"""In-memory cache with a time-to-live (TTL) for forecasts.

The forecast changes roughly once an hour, so there is no point in calling the API
on every page refresh. For now the data is kept in process memory, which is
enough for a single server.
"""

import time
from collections.abc import Callable
from typing import Any


class TTLCache:
    def __init__(self, ttl_seconds: float, clock: Callable[[], float] = time.monotonic):
        # clock can be replaced in tests so we don't have to wait a real hour
        self.ttl_seconds = ttl_seconds
        self._clock = clock
        self._data: dict[Any, tuple[Any, float]] = {}

    def get(self, key: Any) -> Any | None:
        """Return the stored value, or None if it is missing or has expired."""
        item = self._data.get(key)
        if item is None:
            return None

        value, expires_at = item
        if self._clock() >= expires_at:
            del self._data[key]
            return None
        return value

    def put(self, key: Any, value: Any) -> None:
        self._data[key] = (value, self._clock() + self.ttl_seconds)

    def clear(self) -> None:
        self._data.clear()


def location_key(lat: float, lon: float) -> tuple[float, float]:
    """Location rounded to ~1 km, so nearby requests share one cache entry.

    On its own this is NOT a full cache key: requests for the same place but a
    different number of hours would get each other's data. Use forecast_key().
    """
    return (round(lat, 2), round(lon, 2))


def forecast_key(lat: float, lon: float, hours: int) -> tuple[float, float, int]:
    """Cache key for a forecast request: rounded location plus the number of hours.

    A request for 12 hours never gets a cached result for 3 hours.
    """
    return (*location_key(lat, lon), hours)