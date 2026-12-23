from app.running.cache import TTLCache, location_key


class FakeClock:
    """Zegar, który przesuwamy ręcznie zamiast czekać."""

    def __init__(self):
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


def test_cache_returns_saved_value():
    cache = TTLCache(ttl_seconds=3600, clock=FakeClock())
    cache.put("toruń", [1, 2, 3])

    assert cache.get("toruń") == [1, 2, 3]


def test_cache_returns_none_for_missing_key():
    cache = TTLCache(ttl_seconds=3600, clock=FakeClock())

    assert cache.get("bydgoszcz") is None


def test_cache_value_expires_after_ttl():
    clock = FakeClock()
    cache = TTLCache(ttl_seconds=3600, clock=clock)
    cache.put("toruń", "prognoza")

    clock.now = 3599
    assert cache.get("toruń") == "prognoza"

    clock.now = 3600
    assert cache.get("toruń") is None


def test_cache_clear_removes_everything():
    cache = TTLCache(ttl_seconds=3600, clock=FakeClock())
    cache.put("a", 1)
    cache.put("b", 2)

    cache.clear()

    assert cache.get("a") is None
    assert cache.get("b") is None


def test_location_key_rounds_nearby_points_together():
    assert location_key(53.0138, 18.5984) == location_key(53.0141, 18.6012)
    assert location_key(53.01, 18.60) != location_key(53.12, 18.00)