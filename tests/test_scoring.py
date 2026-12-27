from app.running.scoring import score_hour

GOOD = {
    "time": "2026-04-15T15:00",
    "european_aqi": 20,
    "apparent_temperature": 10,
    "precipitation_probability": 0,
    "wind_speed": 10,
    "uv_index": 2,
}


def with_(**changes) -> dict:
    """Good conditions with one or more values changed."""
    return {**GOOD, **changes}


def test_perfect_conditions_give_100():
    result = score_hour(GOOD)

    assert result["score"] == 100
    assert result["reasons"] == []
    assert result["time"] == GOOD["time"]


def test_moderate_air_quality_lowers_score():
    result = score_hour(with_(european_aqi=50))

    assert result["score"] == 85
    assert "umiarkowana jakość powietrza" in result["reasons"]


def test_bad_air_quality_is_not_recommended():
    result = score_hour(with_(european_aqi=90))

    assert result["score"] <= 30
    assert any("niezalecane" in r for r in result["reasons"])


def test_frost_lowers_score():
    assert score_hour(with_(apparent_temperature=-10))["score"] == 70


def test_heat_lowers_score():
    assert score_hour(with_(apparent_temperature=30))["score"] == 70


def test_slightly_warm_is_small_penalty():
    assert score_hour(with_(apparent_temperature=20))["score"] == 90


def test_likely_rain_lowers_score():
    result = score_hour(with_(precipitation_probability=80))

    assert result["score"] == 75
    assert "duża szansa opadów" in result["reasons"]


def test_strong_wind_lowers_score():
    assert score_hour(with_(wind_speed=40))["score"] == 80


def test_high_uv_lowers_score():
    assert score_hour(with_(uv_index=7))["score"] == 85


def test_penalties_add_up():
    result = score_hour(with_(european_aqi=50, apparent_temperature=-10, wind_speed=40))

    assert result["score"] == 100 - 15 - 30 - 20
    assert len(result["reasons"]) == 3


def test_score_never_below_zero():
    worst = with_(
        european_aqi=120,
        apparent_temperature=35,
        precipitation_probability=100,
        wind_speed=60,
        uv_index=10,
    )

    assert score_hour(worst)["score"] == 0


def test_complete_data_has_no_missing_fields():
    assert score_hour(GOOD)["missing_data"] == []


def test_missing_air_quality_gives_no_score():
    result = score_hour(with_(european_aqi=None))

    assert result["score"] is None
    assert result["missing_data"] == ["european_aqi"]


def test_missing_temperature_gives_no_score():
    conditions = dict(GOOD)
    del conditions["apparent_temperature"]

    result = score_hour(conditions)

    assert result["score"] is None
    assert result["missing_data"] == ["apparent_temperature"]


def test_hour_without_any_data_gives_no_score():
    result = score_hour({"time": "2026-12-23T12:00"})

    assert result["score"] is None
    assert len(result["missing_data"]) == 5


def test_missing_optional_values_are_listed_but_still_scored():
    # e.g. the air quality API returns no UV at night
    result = score_hour(with_(uv_index=None, wind_speed=None))

    assert result["score"] == 100
    assert result["missing_data"] == ["wind_speed", "uv_index"]


def test_reasons_still_returned_when_score_is_missing():
    result = score_hour(with_(european_aqi=None, apparent_temperature=-10))

    assert result["score"] is None
    assert "mróz" in result["reasons"]