"""Pamięć podręczna z czasem ważności (TTL) dla prognoz.

Prognoza zmienia się mniej więcej co godzinę, więc nie ma sensu pytać API
przy każdym odświeżeniu strony. Na razie dane trzymamy w pamięci procesu,
co wystarcza na jeden serwer.
"""

import time
from collections.abc import Callable
from typing import Any


class TTLCache:
    def __init__(self, ttl_seconds: float, clock: Callable[[], float] = time.monotonic):
        # clock można podmienić w testach, żeby nie czekać naprawdę godzinę
        self.ttl_seconds = ttl_seconds
        self._clock = clock
        self._data: dict[Any, tuple[Any, float]] = {}

    def get(self, key: Any) -> Any | None:
        """Zwraca zapisaną wartość albo None, gdy jej nie ma lub straciła ważność."""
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
    """Klucz dla lokalizacji zaokrąglony do ok. 1 km.

    Dzięki temu dwa zapytania z prawie tego samego miejsca korzystają z jednego wpisu.
    """
    return (round(lat, 2), round(lon, 2))