from types import SimpleNamespace

from app.agent.wywolania import odczytaj_wywolanie


def wiadomosc(content="", tool_calls=None):
    # Udaje pole `message` z odpowiedzi Ollamy, dzięki temu test nie wymaga modelu
    return SimpleNamespace(content=content, tool_calls=tool_calls)


def test_wywolanie_rozpoznane_przez_ollame():
    funkcja = SimpleNamespace(name="geokoduj", arguments={"nazwa_miejsca": "Toruń"})
    wynik = odczytaj_wywolanie(wiadomosc(tool_calls=[SimpleNamespace(function=funkcja)]))

    assert wynik == ("geokoduj", {"nazwa_miejsca": "Toruń"})


def test_wywolanie_zapisane_w_tekscie():
    # Prawdziwa odpowiedź Bielika z porównania modeli
    tekst = ' {"name":"ocen_warunki_biegu","arguments":{"lat":53.01,"lon":18.6}}'

    assert odczytaj_wywolanie(wiadomosc(tekst)) == (
        "ocen_warunki_biegu",
        {"lat": 53.01, "lon": 18.6},
    )


def test_tekst_po_jsonie_nie_przeszkadza():
    tekst = '{"name": "geokoduj", "arguments": {"nazwa_miejsca": "Toruń"}}</tool_call>'
    assert odczytaj_wywolanie(wiadomosc(tekst)) == ("geokoduj", {"nazwa_miejsca": "Toruń"})


def test_zwykla_odpowiedz_tekstowa():
    assert odczytaj_wywolanie(wiadomosc("Bydgoszcz leży nad Brdą.")) is None


def test_niepoprawny_json():
    assert odczytaj_wywolanie(wiadomosc('{"name": "geokoduj", "arguments":')) is None


def test_json_ktory_nie_jest_wywolaniem():
    assert odczytaj_wywolanie(wiadomosc('{"miasto": "Toruń"}')) is None


def test_polskie_znaki_w_nazwie_parametru():
    # Tak Bielik zapisał promień przy pytaniu o lasy i parki
    tekst = '{"name": "wyszukaj_obiekty", "arguments": {"promień_km": 5, "miejsce": "Toruń"}}'

    assert odczytaj_wywolanie(wiadomosc(tekst)) == (
        "wyszukaj_obiekty",
        {"promien_km": 5, "miejsce": "Toruń"},
    )
