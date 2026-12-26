import json
from types import SimpleNamespace

import pytest

from app.agent.agent import MAKS_KROKOW, odpowiedz_na_pytanie

# Agent wywołuje ocenę biegania, a testy nie mogą zależeć od internetu
pytestmark = pytest.mark.usefixtures("prognoza")


def wywolanie(nazwa, **argumenty):
    # Taki tekst zwraca Bielik, gdy chce wywołać narzędzie
    return json.dumps({"name": nazwa, "arguments": argumenty}, ensure_ascii=False)


class UdawanyModel:
    """Zwraca po kolei przygotowane odpowiedzi i zapamiętuje, co dostał."""

    def __init__(self, *odpowiedzi):
        self.odpowiedzi = list(odpowiedzi)
        self.zapytania = []
        self.wymuszone = []

    def __call__(self, wiadomosci, z_narzedziami, wymus_wywolanie=False):
        self.zapytania.append((list(wiadomosci), z_narzedziami))
        self.wymuszone.append(wymus_wywolanie)
        return SimpleNamespace(content=self.odpowiedzi.pop(0), tool_calls=None)


def nazwy_krokow(wynik):
    return [krok["narzedzie"] for krok in wynik["kroki"]]


def test_czy_dzis_biegac_w_toruniu():
    model = UdawanyModel(
        wywolanie("ocen_warunki_biegu", miejsce="Toruń"),
        "Najlepiej o 15:00, ocena 100/100.",
    )
    wynik = odpowiedz_na_pytanie("Czy dziś biegać w Toruniu?", model=model)

    assert wynik["odpowiedz"] == "Najlepiej o 15:00, ocena 100/100."
    assert nazwy_krokow(wynik) == ["geokoduj", "ocen_warunki_biegu"]
    assert wynik["geojson"] is None

    # Przy drugim zapytaniu model musi już znać wynik oceny
    wiadomosci, _ = model.zapytania[1]
    assert '"najlepsze_godziny": ["15:00"]' in wiadomosci[-1]["content"]


def test_wspolrzedne_pochodza_z_geokodowania():
    model = UdawanyModel(wywolanie("ocen_warunki_biegu", miejsce="Toruń"), "Tak.")
    wynik = odpowiedz_na_pytanie("Czy biegać w Toruniu?", model=model)

    argumenty = wynik["kroki"][1]["argumenty"]
    assert (argumenty["lat"], argumenty["lon"]) == (53.0138, 18.5984)


def test_lasy_i_parki_w_jednym_wywolaniu():
    model = UdawanyModel(
        wywolanie("wyszukaj_obiekty", warstwy=["lasy", "parki"], miejsce="Toruń"),
        "Znalazłem 2 lasy i 3 parki.",
    )
    wynik = odpowiedz_na_pytanie("Znajdź lasy i parki w okolicy Torunia", model=model)

    assert len(wynik["geojson"]["features"]) == 5
    # Model musi wiedzieć, które nazwy to lasy, a które parki
    tresc = model.zapytania[1][0][-1]["content"]
    assert '"lasy": ["Uroczysko Barbarka"' in tresc
    assert '"parki": [' in tresc


def test_kilka_wyszukiwan_trafia_na_jedna_mape():
    model = UdawanyModel(
        wywolanie("wyszukaj_obiekty", warstwy=["lasy"], miejsce="Toruń"),
        wywolanie("wyszukaj_obiekty", warstwy=["parki"], miejsce="Toruń"),
        "Znalazłem 2 lasy i 3 parki.",
    )
    wynik = odpowiedz_na_pytanie("Pokaż lasy i parki koło Torunia", model=model)

    warstwy = {obiekt["properties"]["warstwa"] for obiekt in wynik["geojson"]["features"]}
    assert warstwy == {"lasy", "parki"}
    assert nazwy_krokow(wynik) == ["geokoduj", "wyszukaj_obiekty", "wyszukaj_obiekty"]
    # Do modelu idą same nazwy, bez geometrii
    assert "coordinates" not in str(model.zapytania[-1][0])


def test_nieznane_miejsce_wraca_do_modelu_jako_blad():
    model = UdawanyModel(
        wywolanie("ocen_warunki_biegu", miejsce="Atlantyda"),
        "Nie znam takiego miejsca.",
    )
    wynik = odpowiedz_na_pytanie("Czy biegać w Atlantydzie?", model=model)

    assert wynik["kroki"][0]["blad"] == "Nie znam miejsca: Atlantyda"
    assert "Nie znam miejsca" in model.zapytania[1][0][-1]["content"]


def test_model_opisuje_plan_zamiast_dzialac():
    # Tak Bielik odpowiedział na pytanie, dlaczego wieczorem jest gorzej
    model = UdawanyModel(
        "Aby odpowiedzieć na pytanie, muszę wykonać kilka kroków.",
        wywolanie("ocen_warunki_biegu", miejsce="Toruń"),
        "Najlepiej o 15:00.",
    )
    wynik = odpowiedz_na_pytanie("O której dziś biegać w Toruniu?", model=model)

    assert model.wymuszone == [False, True, False]
    assert nazwy_krokow(wynik) == ["geokoduj", "ocen_warunki_biegu"]
    assert wynik["odpowiedz"] == "Najlepiej o 15:00."


def test_pytanie_bez_potrzeby_narzedzi():
    model = UdawanyModel("Cześć! W czym mogę pomóc?", wywolanie("brak"))
    wynik = odpowiedz_na_pytanie("Cześć", model=model)

    assert wynik["odpowiedz"] == "Cześć! W czym mogę pomóc?"
    assert wynik["kroki"] == []


def test_brak_miejsca_podpowiada_wymagane_parametry():
    model = UdawanyModel(
        wywolanie("ocen_warunki_biegu"),
        wywolanie("ocen_warunki_biegu", miejsce="Toruń"),
        "Najlepiej o 15:00.",
    )
    wynik = odpowiedz_na_pytanie("Czy biegać w Toruniu?", model=model)

    assert "Wymagane: miejsce." in model.zapytania[1][0][-1]["content"]
    assert wynik["odpowiedz"] == "Najlepiej o 15:00."


def test_powtorzone_wywolanie_konczy_petle():
    ocena = wywolanie("ocen_warunki_biegu", miejsce="Toruń")
    model = UdawanyModel(ocena, ocena, "Tak, o 15:00.")
    wynik = odpowiedz_na_pytanie("Czy biegać?", model=model)

    assert nazwy_krokow(wynik) == ["geokoduj", "ocen_warunki_biegu"]
    # Ostatnie zapytanie jest już bez narzędzi
    assert model.zapytania[-1][1] is False


def test_limit_krokow():
    model = UdawanyModel(
        wywolanie("geokoduj", nazwa_miejsca="Toruń"),
        wywolanie("geokoduj", nazwa_miejsca="Bydgoszcz"),
        wywolanie("geokoduj", nazwa_miejsca="Warszawa"),
        "Gotowe.",
    )
    wynik = odpowiedz_na_pytanie("Podaj współrzędne miast", model=model)

    assert len(model.zapytania) == MAKS_KROKOW
    assert wynik["odpowiedz"] == "Gotowe."


def test_model_poprawia_bledne_parametry():
    model = UdawanyModel(
        wywolanie("wyszukaj_obiekty", warstwy=["lasy"], miejsce="Toruń", odleglosc=5),
        wywolanie("wyszukaj_obiekty", warstwy=["lasy"], miejsce="Toruń", promien_km=5),
        "Znalazłem 2 lasy.",
    )
    wynik = odpowiedz_na_pytanie("Znajdź lasy koło Torunia", model=model)

    assert wynik["kroki"][1]["blad"] == "niepoprawne parametry: odleglosc"
    assert "wywołaj narzędzie jeszcze raz" in model.zapytania[1][0][-1]["content"]
    assert len(wynik["geojson"]["features"]) == 2
