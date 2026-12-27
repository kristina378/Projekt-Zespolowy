import pytest

from app.agent import tools
from app.agent.tools import (
    NARZEDZIA,
    OPISY_NARZEDZI,
    geokoduj,
    ocen_warunki_biegu,
    wyszukaj_obiekty,
    wywolaj_narzedzie,
)
from app.running.open_meteo import OpenMeteoAPIError


def test_geokoduj_zwraca_wspolrzedne_torunia():
    wynik = geokoduj("Toruń")

    assert wynik["nazwa"] == "Toruń"
    assert wynik["lat"] == pytest.approx(53.01, abs=0.01)
    assert wynik["lon"] == pytest.approx(18.60, abs=0.01)


def test_geokoduj_ignoruje_wielkosc_liter_i_spacje():
    assert geokoduj("  toruń ")["lat"] == geokoduj("TORUŃ")["lat"]


def test_geokoduj_nieznane_miejsce():
    with pytest.raises(ValueError):
        geokoduj("Atlantyda")


def test_wyszukaj_obiekty_zwraca_geojson():
    wynik = wyszukaj_obiekty("parki", 53.01, 18.60, 5)

    assert wynik["type"] == "FeatureCollection"
    assert len(wynik["features"]) > 0
    for obiekt in wynik["features"]:
        assert obiekt["properties"]["warstwa"] == "parki"
        # GeoJSON: najpierw długość (ok. 18), potem szerokość (ok. 53)
        lon, lat = obiekt["geometry"]["coordinates"]
        assert lon < lat


def test_wyszukaj_obiekty_kilka_warstw():
    wynik = wyszukaj_obiekty(["lasy", "parki"], 53.01, 18.60, 5)

    warstwy = [obiekt["properties"]["warstwa"] for obiekt in wynik["features"]]
    assert warstwy == ["lasy", "lasy", "parki", "parki", "parki"]


def test_wyszukaj_obiekty_nieznana_warstwa():
    with pytest.raises(ValueError):
        wyszukaj_obiekty("baseny", 53.01, 18.60, 5)


def test_ocen_warunki_biegu_wybiera_najlepsza_godzine(prognoza):
    wynik = ocen_warunki_biegu(53.01, 18.60)

    assert wynik["najlepsze_godziny"] == ["15:00"]
    assert wynik["najlepsza_ocena"] == 100


def test_godziny_z_ta_sama_ocena_sa_polaczone(prognoza):
    wynik = ocen_warunki_biegu(53.01, 18.60)

    assert wynik["prognoza"] == [
        {"godziny": "od 12:00 do 14:00", "ocena": 90, "co_obniza_ocene": ["możliwe opady"]},
        {"godziny": "15:00", "ocena": 100, "co_obniza_ocene": []},
        {"godziny": "od 16:00 do 23:00", "ocena": 90, "co_obniza_ocene": ["możliwe opady"]},
    ]


def test_smog_obniza_ocene(prognoza):
    _, powietrze = prognoza
    for godzina in powietrze:
        godzina["european_aqi"] = 100

    assert ocen_warunki_biegu(53.01, 18.60)["najlepsza_ocena"] == 30


def test_ocena_ostrzega_ze_nie_uwzglednia_alergii(prognoza):
    assert "brzoza" in ocen_warunki_biegu(53.01, 18.60, alergie=["brzoza"])["uwaga"]
    assert "uwaga" not in ocen_warunki_biegu(53.01, 18.60)


def test_godziny_po_polnocy_sa_oznaczone_jako_jutro(prognoza):
    pogoda, powietrze = prognoza
    pogoda[:] = [
        {"time": "2026-12-26T23:00", "apparent_temperature": 10},
        {"time": "2026-12-27T00:00", "apparent_temperature": 10},
    ]
    powietrze[:] = [{"time": g["time"], "european_aqi": 20} for g in pogoda]

    assert ocen_warunki_biegu(53.01, 18.60)["najlepsze_godziny"] == ["od 23:00 do jutro 00:00"]


def test_druga_ocena_nie_pyta_open_meteo(prognoza, monkeypatch):
    pierwsza = ocen_warunki_biegu(53.01, 18.60)

    def blad(*args):
        raise AssertionError("dane powinny pochodzić z pamięci podręcznej")

    monkeypatch.setattr(tools, "get_forecast", blad)
    assert ocen_warunki_biegu(53.01, 18.60) == pierwsza


def test_open_meteo_nie_odpowiada(prognoza, monkeypatch):
    def blad(*args):
        raise OpenMeteoAPIError("timeout")

    monkeypatch.setattr(tools, "get_air_quality", blad)
    with pytest.raises(ValueError, match="Open-Meteo"):
        ocen_warunki_biegu(53.01, 18.60)


def test_kazdy_opis_ma_swoja_funkcje():
    # Jeśli opis i funkcja się rozjadą, model wywoła coś, czego nie ma
    nazwy_z_opisow = {opis["function"]["name"] for opis in OPISY_NARZEDZI}
    assert nazwy_z_opisow == set(NARZEDZIA)


def test_wywolaj_narzedzie_po_nazwie():
    wynik = wywolaj_narzedzie("geokoduj", {"nazwa_miejsca": "Bydgoszcz"})
    assert wynik["nazwa"] == "Bydgoszcz"


def test_wywolaj_nieznane_narzedzie():
    with pytest.raises(ValueError):
        wywolaj_narzedzie("zamow_pizze", {})


def test_liczby_podane_jako_tekst(prognoza):
    # Tak parametry przekazała Llama 3.2 przy porównaniu modeli
    argumenty = {"lat": "53.01", "lon": "18.60", "godziny": "3", "alergie": []}
    wynik = wywolaj_narzedzie("ocen_warunki_biegu", argumenty)

    # Trzy godziny od 12:00, wszystkie z tą samą oceną
    assert wynik["najlepsze_godziny"] == ["od 12:00 do 14:00"]


def test_parametr_ktory_nie_jest_liczba():
    with pytest.raises(ValueError):
        wywolaj_narzedzie("ocen_warunki_biegu", {"lat": "Toruń", "lon": "18.60"})
