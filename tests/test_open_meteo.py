import json
from pathlib import Path

import httpx
import pytest

from app.running.open_meteo import (
    FORECAST_URL,
    OpenMeteoAPIError,
    get_forecast,
    parse_forecast,
)

FIXTURE = Path(__file__).parent / "fixtures" / "open_meteo_forecast.json"


def load_fixture() -> dict:
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def test_parse_forecast_returns_one_entry_per_hour():
    data = load_fixture()
    hours = parse_forecast(data)

    assert len(hours) == len(data["hourly"]["time"])
    first = hours[0]
    assert set(first) == {
        "time",
        "temperature",
        "apparent_temperature",
        "precipitation_probability",
        "wind_speed",
    }
    assert first["time"] == data["hourly"]["time"][0]
    assert first["temperature"] == data["hourly"]["temperature_2m"][0]


def test_get_forecast_sends_correct_request():
    sent = {}

    def fake_api(request: httpx.Request) -> httpx.Response:
        sent["url"] = str(request.url)
        sent["params"] = dict(request.url.params)
        return httpx.Response(200, json=load_fixture())

    client = httpx.Client(transport=httpx.MockTransport(fake_api))
    hours = get_forecast(53.01, 18.6, hours=12, client=client)

    assert sent["url"].startswith(FORECAST_URL)
    assert sent["params"]["latitude"] == "53.01"
    assert sent["params"]["longitude"] == "18.6"
    assert sent["params"]["forecast_hours"] == "12"
    assert "temperature_2m" in sent["params"]["hourly"]
    assert len(hours) == 12


def test_get_forecast_http_error():
    def fake_api(request: httpx.Request) -> httpx.Response:
        return httpx.Response(500)

    client = httpx.Client(transport=httpx.MockTransport(fake_api))
    with pytest.raises(OpenMeteoAPIError):
        get_forecast(53.01, 18.6, client=client)


def test_get_forecast_time_out():
    def fake_api(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectTimeout("timeout", request=request)

    client = httpx.Client(transport=httpx.MockTransport(fake_api))
    with pytest.raises(OpenMeteoAPIError):
        get_forecast(53.01, 18.6, client=client)


def test_get_forecast_request_error():
    def fake_api(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection failed", request=request)

    client = httpx.Client(transport=httpx.MockTransport(fake_api))
    with pytest.raises(OpenMeteoAPIError):
        get_forecast(53.01, 18.6, client=client)


def test_get_forecast_value_error():
    def fake_api(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text="not json")

    client = httpx.Client(transport=httpx.MockTransport(fake_api))
    with pytest.raises(OpenMeteoAPIError):
        get_forecast(53.01, 18.6, client=client)


def test_parse_forecast_unexpected_structure():
    with pytest.raises(OpenMeteoAPIError):
        parse_forecast({})
