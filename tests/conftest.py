import pytest

from app.agent import tools


@pytest.fixture
def prognoza(monkeypatch):
    """Podstawia stałą prognozę zamiast pytać Open-Meteo.

    Godziny od 12:00 do 23:00, przez cały dzień możliwe opady (90 punktów),
    a o 15:00 bez opadów (100 punktów). Test może zmienić zwracane listy.
    """
    pogoda = [
        {
            "time": f"2026-12-26T{godzina}:00",
            "apparent_temperature": 10,
            "precipitation_probability": 0 if godzina == 15 else 50,
            "wind_speed": 10,
        }
        for godzina in range(12, 24)
    ]
    powietrze = [{"time": g["time"], "european_aqi": 20, "uv_index": 1} for g in pogoda]

    monkeypatch.setattr(tools, "get_forecast", lambda lat, lon, godziny: pogoda[:godziny])
    monkeypatch.setattr(tools, "get_air_quality", lambda lat, lon, godziny: powietrze[:godziny])

    # Zapisane oceny z innego testu mogłyby przykryć podstawioną prognozę
    tools.OCENY_CACHE.clear()
    yield pogoda, powietrze
    tools.OCENY_CACHE.clear()
