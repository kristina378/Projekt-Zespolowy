import json
from pathlib import Path

import httpx
import pytest

from app.running.open_meteo import (
    AIR_QUALITY_FIELDS,
    AIR_QUALITY_URL,
    OpenMeteoAPIError,
    get_air_quality,
    parse_air_quality,
)

FIXTURE = Path(__file__).parent / "fixtures" / "open_meteo_air_quality.json"


def load_fixture() -> dict:
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def test_parse_air_quality_returns_one_entry_per_hour():
    data = load_fixture()
    hours = parse_air_quality(data)

    assert len(hours) == len(data["hourly"]["time"])
    first = hours[0]
    assert set(first) == {"time", *AIR_QUALITY_FIELDS}
    assert first["european_aqi"] == data["hourly"]["european_aqi"][0]
    assert first["birch_pollen"] == data["hourly"]["birch_pollen"][0]


def test_parse_air_quality_accepts_missing_pollen():
    # Poza sezonem pylenia API zwraca null zamiast wartości pyłków
    data = load_fixture()
    data["hourly"]["birch_pollen"] = [None] * len(data["hourly"]["time"])

    hours = parse_air_quality(data)

    assert hours[0]["birch_pollen"] is None


def test_get_air_quality_sends_correct_request():
    sent = {}

    def fake_api(request: httpx.Request) -> httpx.Response:
        sent["url"] = str(request.url)
        sent["params"] = dict(request.url.params)
        return httpx.Response(200, json=load_fixture())

    client = httpx.Client(transport=httpx.MockTransport(fake_api))
    hours = get_air_quality(53.01, 18.6, hours=12, client=client)

    assert sent["url"].startswith(AIR_QUALITY_URL)
    assert sent["params"]["forecast_hours"] == "12"
    assert "european_aqi" in sent["params"]["hourly"]
    assert "birch_pollen" in sent["params"]["hourly"]
    assert len(hours) == 12


def test_get_air_quality_http_error():
    def fake_api(request: httpx.Request) -> httpx.Response:
        return httpx.Response(503)

    client = httpx.Client(transport=httpx.MockTransport(fake_api))
    with pytest.raises(OpenMeteoAPIError):
        get_air_quality(53.01, 18.6, client=client)


def test_parse_air_quality_unexpected_structure():
    with pytest.raises(OpenMeteoAPIError):
        parse_air_quality({"hourly": {"time": ["2026-04-15T09:00"]}})