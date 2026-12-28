"""Running conditions score on a 0-100 scale.

The score is computed by this algorithm, not by the language model, so the result
is predictable and testable. The AI agent only describes the result in words.
"""

from app.running import thresholds as t


def _aqi_penalty(aqi: float | None) -> tuple[int, str | None]:
    if aqi is None or aqi <= t.AQI_OK:
        return 0, None
    if aqi <= t.AQI_MODERATE:
        return t.AQI_MODERATE_PENALTY, "umiarkowana jakość powietrza"
    if aqi <= t.AQI_POOR:
        return t.AQI_POOR_PENALTY, "słaba jakość powietrza"
    return t.AQI_BAD_PENALTY, "zła jakość powietrza – bieganie niezalecane"


def _temperature_penalty(temp: float | None) -> tuple[int, str | None]:
    if temp is None or t.TEMP_IDEAL_MIN <= temp <= t.TEMP_IDEAL_MAX:
        return 0, None
    if temp < t.TEMP_FROST:
        return t.TEMP_FROST_PENALTY, "mróz"
    if temp < t.TEMP_IDEAL_MIN:
        return t.TEMP_COLD_PENALTY, "zimno"
    if temp > t.TEMP_HOT:
        return t.TEMP_HOT_PENALTY, "upał"
    return t.TEMP_WARM_PENALTY, "ciepło"


def _rain_penalty(probability: float | None) -> tuple[int, str | None]:
    if probability is None or probability <= t.RAIN_POSSIBLE:
        return 0, None
    if probability <= t.RAIN_LIKELY:
        return t.RAIN_POSSIBLE_PENALTY, "możliwe opady"
    return t.RAIN_LIKELY_PENALTY, "duża szansa opadów"


def _wind_penalty(speed: float | None) -> tuple[int, str | None]:
    if speed is None or speed <= t.WIND_STRONG:
        return 0, None
    return t.WIND_STRONG_PENALTY, "silny wiatr"


def _uv_penalty(uv: float | None) -> tuple[int, str | None]:
    if uv is None or uv < t.UV_HIGH:
        return 0, None
    return t.UV_HIGH_PENALTY, "wysokie UV – lepiej biegać rano albo wieczorem"


# Fields the score is built from, in the order they are checked.
SCORED_FIELDS = [
    "european_aqi",
    "apparent_temperature",
    "precipitation_probability",
    "wind_speed",
    "uv_index",
]

# Without these the score would be misleading (e.g. 100 while the air is bad),
# so in that case we return no score at all.
REQUIRED_FIELDS = ["european_aqi", "apparent_temperature"]


def score_hour(conditions: dict) -> dict:
    """Score a single hour. Returns the time, a 0-100 score, the reasons it was lowered
    and the list of fields that had no data.

    `conditions` is a dict with weather and air quality data for one hour.
    If air quality or temperature is missing, "score" is None, because without them
    we can't tell whether it's a good time to run. Other missing values
    (rain, wind, UV) don't lower the score, but they are listed in "missing_data".
    """
    missing = [field for field in SCORED_FIELDS if conditions.get(field) is None]

    penalties = [
        _aqi_penalty(conditions.get("european_aqi")),
        _temperature_penalty(conditions.get("apparent_temperature")),
        _rain_penalty(conditions.get("precipitation_probability")),
        _wind_penalty(conditions.get("wind_speed")),
        _uv_penalty(conditions.get("uv_index")),
    ]
    reasons = [reason for _, reason in penalties if reason]

    score: int | None
    if any(field in missing for field in REQUIRED_FIELDS):
        score = None
    else:
        score = max(0, min(100, 100 - sum(points for points, _ in penalties)))

    return {
        "time": conditions.get("time"),
        "score": score,
        "reasons": reasons,
        "missing_data": missing,
    }