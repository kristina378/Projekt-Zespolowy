"""Klient Open-Meteo: godzinowa prognoza pogody.

Dokumentacja API: https://open-meteo.com/en/docs
API jest darmowe do zastosowań niekomercyjnych i nie wymaga klucza.
W aplikacji trzeba podać źródło danych: Open-Meteo.
"""

import httpx

FORECAST_URL = "https://api.open-meteo.com/v1/forecast"

HOURLY_FIELDS = [
    "temperature_2m",
    "apparent_temperature",
    "precipitation_probability",
    "wind_speed_10m",
]

class OpenMeteoAPIError(Exception):
    """Universal exception class for Open Meteo API Error"""

def get_forecast(
    lat: float, lon: float, hours: int = 12, client: httpx.Client | None = None
) -> list[dict]:
    """Pobiera prognozę na najbliższe `hours` godzin dla podanych współrzędnych.

    Zwraca listę słowników, po jednym na godzinę.
    Parametr `client` służy do testów – w aplikacji można go pominąć.
    """
    params: dict[str, str | int | float] = { # mypy optional fix
        "latitude": lat,
        "longitude": lon,
        "hourly": ",".join(HOURLY_FIELDS),
        "forecast_hours": hours,
        "timezone": "Europe/Warsaw",
    }
    try:
        if client is None:
            with httpx.Client(timeout=10) as own_client:
                response = own_client.get(FORECAST_URL, params=params)
        else:
            response = client.get(FORECAST_URL, params=params)
        response.raise_for_status()

        data = response.json()
    
    except httpx.TimeoutException as exc:
        raise OpenMeteoAPIError("Open-Meteo request timed out") from exc
    except httpx.HTTPStatusError as exc:
        raise OpenMeteoAPIError(f"Http error code: {exc.response.status_code}") from exc
    except httpx.RequestError as exc:
        raise OpenMeteoAPIError("Could not connect to Open-Meteo") from exc
    except ValueError as exc:
        raise OpenMeteoAPIError("Open-Meteo returned invalid JSON") from exc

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
    