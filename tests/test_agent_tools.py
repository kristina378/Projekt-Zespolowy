import pytest

from app.agent.tools import (
    NARZEDZIA,
    OPISY_NARZEDZI,
    geokoduj,
    ocen_warunki_biegu,
    wyszukaj_obiekty,
    wywolaj_narzedzie,
)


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


def test_ocen_warunki_biegu_wybiera_najlepsza_godzine():
    wynik = ocen_warunki_biegu(53.01, 18.60)

    najwyzsza = max(o["ocena"] for o in wynik["oceny"])
    assert wynik["najlepsza_ocena"] == najwyzsza
    assert all(0 <= o["ocena"] <= 100 for o in wynik["oceny"])


def test_ocen_warunki_biegu_liczba_godzin_i_alergie():
    wynik = ocen_warunki_biegu(53.01, 18.60, godziny=3, alergie=["brzoza"])

    assert len(wynik["oceny"]) == 3
    assert wynik["uwzglednione_alergie"] == ["brzoza"]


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


def test_liczby_podane_jako_tekst():
    # Tak parametry przekazała Llama 3.2 przy porównaniu modeli
    argumenty = {"lat": "53.01", "lon": "18.60", "godziny": "3", "alergie": []}
    wynik = wywolaj_narzedzie("ocen_warunki_biegu", argumenty)

    assert len(wynik["oceny"]) == 3


def test_parametr_ktory_nie_jest_liczba():
    with pytest.raises(ValueError):
        wywolaj_narzedzie("ocen_warunki_biegu", {"lat": "Toruń", "lon": "18.60"})
