from app.running.conditions import merge_hourly

FORECAST = [
    {"time": "2026-04-15T09:00", "apparent_temperature": 8, "wind_speed": 12},
    {"time": "2026-04-15T10:00", "apparent_temperature": 10, "wind_speed": 14},
]
AIR = [
    {"time": "2026-04-15T09:00", "european_aqi": 30, "birch_pollen": 40},
    {"time": "2026-04-15T10:00", "european_aqi": 35, "birch_pollen": 55},
]


def test_merge_joins_data_from_the_same_hour():
    merged = merge_hourly(FORECAST, AIR)

    assert len(merged) == 2
    assert merged[0] == {
        "time": "2026-04-15T09:00",
        "apparent_temperature": 8,
        "wind_speed": 12,
        "european_aqi": 30,
        "birch_pollen": 40,
    }


def test_merge_keeps_forecast_order_and_hours():
    air_reversed = list(reversed(AIR))

    merged = merge_hourly(FORECAST, air_reversed)

    assert [h["time"] for h in merged] == ["2026-04-15T09:00", "2026-04-15T10:00"]
    assert merged[1]["european_aqi"] == 35


def test_merge_without_air_data_keeps_weather():
    merged = merge_hourly(FORECAST, [])

    assert merged[0] == FORECAST[0]


def test_merge_ignores_air_hours_not_in_forecast():
    extra = AIR + [{"time": "2026-04-15T11:00", "european_aqi": 90}]

    merged = merge_hourly(FORECAST, extra)

    assert len(merged) == 2