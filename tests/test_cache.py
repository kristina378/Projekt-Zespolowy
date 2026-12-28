from app.running.cache import TTLCache, forecast_key, location_key


class FakeClock:
    """A clock we move by hand instead of waiting."""

    def __init__(self):
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


def test_cache_returns_saved_value():
    cache = TTLCache(ttl_seconds=3600, clock=FakeClock())
    cache.put("torun", [1, 2, 3])

    assert cache.get("torun") == [1, 2, 3]


def test_cache_returns_none_for_missing_key():
    cache = TTLCache(ttl_seconds=3600, clock=FakeClock())

    assert cache.get("bydgoszcz") is None


def test_cache_value_expires_after_ttl():
    clock = FakeClock()
    cache = TTLCache(ttl_seconds=3600, clock=clock)
    cache.put("torun", "forecast")

    clock.now = 3599
    assert cache.get("torun") == "forecast"

    clock.now = 3600
    assert cache.get("torun") is None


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


def test_forecast_key_depends_on_hours():
    assert forecast_key(53.01, 18.60, 3) != forecast_key(53.01, 18.60, 12)


def test_forecast_key_rounds_location():
    assert forecast_key(53.0138, 18.5984, 12) == forecast_key(53.0141, 18.6012, 12)


def test_different_hours_do_not_share_cached_data():
    cache = TTLCache(ttl_seconds=3600, clock=FakeClock())
    cache.put(forecast_key(53.01, 18.60, 3), ["3 hours"])

    assert cache.get(forecast_key(53.01, 18.60, 12)) is None