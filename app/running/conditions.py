"""Merge the weather forecast and air quality into a single list of hours.

Open-Meteo has two separate APIs (weather and air quality), while the scoring
algorithm needs all the data for a given hour at once.
"""


def merge_hourly(forecast: list[dict], air_quality: list[dict]) -> list[dict]:
    """Join data for the same hour (by the "time" field).

    The order and the list of hours come from the weather forecast. If air quality
    data is missing for an hour, only the weather data is kept - the scoring
    algorithm ignores missing values.
    """
    air_by_time = {hour["time"]: hour for hour in air_quality}

    merged = []
    for hour in forecast:
        air = air_by_time.get(hour["time"], {})
        merged.append({**air, **hour})
    return merged