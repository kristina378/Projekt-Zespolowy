"""Klient Open-Meteo: godzinowa prognoza pogody.

Dokumentacja API: https://open-meteo.com/en/docs
API jest darmowe do zastosowań niekomercyjnych i nie wymaga klucza.
W aplikacji trzeba podać źródło danych: Open-Meteo.
"""

import httpx

FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
AIR_QUALITY_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"

HOURLY_FIELDS = [
    "temperature_2m",
    "apparent_temperature",
    "precipitation_probability",
    "wind_speed_10m",
]

# Pyłki są dostępne tylko w Europie i tylko w sezonie pylenia –
# poza sezonem API zwraca dla nich wartości null (w Pythonie None).
AIR_QUALITY_FIELDS = [
    "pm10",
    "pm2_5",
    "european_aqi",
    "uv_index",
    "alder_pollen",
    "birch_pollen",
    "grass_pollen",
    "mugwort_pollen",
    "ragweed_pollen",
]

class OpenMeteoAPIError(Exception):
    """Universal exception class for Open Meteo API Error"""

def _fetch_json(url: str, params: dict, client: httpx.Client | None = None) -> dict:
    """Wysyła zapytanie GET do Open-Meteo i zwraca odpowiedź jako słownik.

    Wspólne dla prognozy pogody i jakości powietrza, żeby obsługa błędów
    była w jednym miejscu.
    """
    try:
        if client is None:
            with httpx.Client(timeout=10) as own_client:
                response = own_client.get(url, params=params)
        else:
            response = client.get(url, params=params)
        response.raise_for_status()

        return response.json()

    except httpx.TimeoutException as exc:
        raise OpenMeteoAPIError("Open-Meteo request timed out") from exc
    except httpx.HTTPStatusError as exc:
        raise OpenMeteoAPIError(f"Http error code: {exc.response.status_code}") from exc
    except httpx.RequestError as exc:
        raise OpenMeteoAPIError("Could not connect to Open-Meteo") from exc
    except ValueError as exc:
        raise OpenMeteoAPIError("Open-Meteo returned invalid JSON") from exc


def get_forecast(
    lat: float, lon: float, hours: int = 12, client: httpx.Client | None = None
) -> list[dict]:
    """Pobiera prognozę na najbliższe `hours` godzin dla podanych współrzędnych.

    Zwraca listę słowników, po jednym na godzinę.
    Parametr `client` służy do testów – w aplikacji można go pominąć.
    """
    params: dict[str, str | int | float] = {  # mypy optional fix
        "latitude": lat,
        "longitude": lon,
        "hourly": ",".join(HOURLY_FIELDS),
        "forecast_hours": hours,
        "timezone": "Europe/Warsaw",
    }
    data = _fetch_json(FORECAST_URL, params, client)
    return parse_forecast(data)


def parse_forecast(data: dict) -> list[dict]:
    """Zamienia odpowiedź API (osobne listy dla każdej wielkości) na listę godzin."""

    try:
        hourly = data["hourly"]
        return [
            {
                "time": time,
                "temperature": hourly["temperature_2m"][i],
                "apparent_temperature": hourly["apparent_temperature"][i],
                "precipitation_probability": hourly["precipitation_probability"][i],
                "wind_speed": hourly["wind_speed_10m"][i],
            }
            for i, time in enumerate(hourly["time"])
        ]
    except (KeyError, IndexError, TypeError) as exc:
        raise OpenMeteoAPIError("unexpected response structure") from exc


def get_air_quality(
    lat: float, lon: float, hours: int = 12, client: httpx.Client | None = None
) -> list[dict]:
    """Pobiera jakość powietrza, indeks UV i pyłki na najbliższe `hours` godzin.

    Dane pochodzą z modelu CAMS, więc w aplikacji trzeba podać źródło:
    Open-Meteo i CAMS.
    """
    params: dict[str, str | int | float] = {
        "latitude": lat,
        "longitude": lon,
        "hourly": ",".join(AIR_QUALITY_FIELDS),
        "forecast_hours": hours,
        "timezone": "Europe/Warsaw",
    }
    data = _fetch_json(AIR_QUALITY_URL, params, client)
    return parse_air_quality(data)


def parse_air_quality(data: dict) -> list[dict]:
    """Zamienia odpowiedź API jakości powietrza na listę godzin.

    Nazwy pól zostają takie jak w API (np. "birch_pollen"),
    żeby łatwo było je porównać z dokumentacją.
    """
    try:
        hourly = data["hourly"]
        return [
            {"time": time, **{field: hourly[field][i] for field in AIR_QUALITY_FIELDS}}
            for i, time in enumerate(hourly["time"])
        ]
    except (KeyError, IndexError, TypeError) as exc:
        raise OpenMeteoAPIError("unexpected response structure") from exc