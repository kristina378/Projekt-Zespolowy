"""Pierwsza wersja agenta: pytanie -> funkcja -> odpowiedź.

Model tylko wybiera narzędzie i opisuje wynik słowami. Same obliczenia
wykonują funkcje z tools.py.

Uruchomienie (z głównego folderu repo, przy działającej Ollamie):
    python -m app.agent.agent
"""

import json
import os
import time

import ollama
from pydantic import ValidationError

from app.agent.tools import (
    NARZEDZIA,
    OPISY_NARZEDZI,
    wywolaj_narzedzie,
    zamien_miejsce_na_wspolrzedne,
)
from app.agent.wywolania import odczytaj_wywolanie

# Model można zmienić bez ruszania kodu, ustawiając zmienną AGENT_MODEL
MODEL = os.getenv("AGENT_MODEL") or "SpeakLeash/bielik-minitron-7B-v3.0-instruct:Q4_K_M"

# Każdy krok to jedno zapytanie do modelu, czyli kilkanaście sekund na laptopie.
# Limit chroni też przed sytuacją, w której model w kółko wywołuje narzędzia.
MAKS_KROKOW = 4

INSTRUKCJA = (
    "Jesteś asystentem do analiz danych przestrzennych i planowania biegania. "
    "Dane zdobywaj narzędziami, nie odpowiadaj z pamięci. "
    "Nie opisuj, co zamierzasz zrobić, tylko od razu wywołaj narzędzie. "
    "Gdy masz już wyniki, odpowiedz po polsku w 2-3 zdaniach, "
    "tylko na ich podstawie. Jeśli narzędzie zwróciło błąd, napisz o tym."
)


# Format, który wymusza na modelu wywołanie narzędzia zamiast zwykłego tekstu.
# „brak” zostawia mu wyjście, gdy pytanie nie wymaga żadnych danych, np. „Cześć”.
FORMAT_WYWOLANIA = {
    "type": "object",
    "properties": {
        "name": {"type": "string", "enum": [*NARZEDZIA, "brak"]},
        "arguments": {"type": "object"},
    },
    "required": ["name", "arguments"],
}

WYMAGANE_PARAMETRY = {
    opis["function"]["name"]: opis["function"]["parameters"]["required"] for opis in OPISY_NARZEDZI
}


def zapytaj_model(wiadomosci: list[dict], z_narzedziami: bool, wymus_wywolanie: bool = False):
    """Wysyła rozmowę do Ollamy i zwraca wiadomość od modelu."""
    odpowiedz = ollama.chat(
        model=MODEL,
        messages=wiadomosci,
        tools=OPISY_NARZEDZI if z_narzedziami else None,
        format=FORMAT_WYWOLANIA if wymus_wywolanie else None,
        options={"temperature": 0},
    )
    return odpowiedz.message


def odpowiedz_na_pytanie(pytanie: str, model=zapytaj_model) -> dict:
    """Prowadzi rozmowę z modelem, aż ten odpowie na pytanie użytkownika.

    Zwraca tekst odpowiedzi, listę wykonanych kroków i obiekty na mapę (GeoJSON).
    Parametr `model` pozwala w testach podstawić funkcję udającą model.
    """
    wiadomosci = [
        {"role": "system", "content": INSTRUKCJA},
        {"role": "user", "content": pytanie},
    ]
    kroki = []
    obiekty = []
    poprzednie = []
    tekst = ""
    wymus = False

    for _ in range(MAKS_KROKOW - 1):
        wiadomosc = model(wiadomosci, z_narzedziami=True, wymus_wywolanie=wymus)
        wywolanie = odczytaj_wywolanie(wiadomosc)

        if wymus and (wywolanie is None or wywolanie[0] == "brak"):
            # Pytanie nie wymaga danych, więc wystarczy poprzednia odpowiedź
            return _wynik(tekst, kroki, obiekty)

        if wywolanie is None:
            tekst = (wiadomosc.content or "").strip()
            if kroki:
                break

            # Bielik czasem tylko opisuje, co zamierza zrobić, i na tym kończy.
            # Pytamy jeszcze raz, tym razem wymuszając wywołanie narzędzia.
            wymus = True
            wiadomosci.append({"role": "assistant", "content": tekst})
            wiadomosci.append({
                "role": "user",
                "content": "Wywołaj teraz narzędzie. Jeśli żadne nie jest potrzebne, podaj nazwę brak.",
            })
            continue

        wymus = False
        tekst = ""

        # To samo wywołanie drugi raz nic nie wniesie, więc przechodzimy do odpowiedzi
        if wywolanie in poprzednie:
            break
        poprzednie.append(wywolanie)

        nazwa, argumenty = wywolanie
        wynik = _wykonaj(nazwa, argumenty, kroki)
        if wynik.get("type") == "FeatureCollection":
            obiekty += wynik["features"]

        # Wynik przekazujemy jako zwykłą wiadomość użytkownika,
        # bo szablon Bielika nie obsługuje osobnej roli dla wyników narzędzi
        wiadomosci.append({
            "role": "assistant",
            "content": json.dumps({"name": nazwa, "arguments": argumenty}, ensure_ascii=False),
        })
        wiadomosci.append({
            "role": "user",
            "content": f"Wynik narzędzia {nazwa}: {_skrot_dla_modelu(wynik)}",
        })

    if tekst:
        return _wynik(tekst, kroki, obiekty)

    # Ostatnie zapytanie jest bez narzędzi, żeby model musiał już odpowiedzieć tekstem
    wiadomosci.append({"role": "user", "content": f"Odpowiedz teraz krótko na pytanie: {pytanie}"})
    wiadomosc = model(wiadomosci, z_narzedziami=False)
    tekst = (wiadomosc.content or "").strip()
    return _wynik(tekst, kroki, obiekty)


def _wykonaj(nazwa: str, argumenty: dict, kroki: list[dict]) -> dict:
    """Uruchamia narzędzie i dopisuje je do listy kroków."""
    try:
        if "miejsce" in argumenty:
            miejsce = argumenty["miejsce"]
            argumenty = zamien_miejsce_na_wspolrzedne(argumenty)
            # Geokodowanie robi kod, a nie model, ale w krokach też ma być widoczne.
            # Gdy kilka narzędzi dotyczy tego samego miejsca, wystarczy jeden wpis.
            geokodowanie = {"narzedzie": "geokoduj", "argumenty": {"nazwa_miejsca": miejsce}, "blad": None}
            if geokodowanie not in kroki:
                kroki.append(geokodowanie)

        wynik = wywolaj_narzedzie(nazwa, argumenty)
        blad = None
    except ValidationError as wyjatek:
        # Pełny komunikat Pydantica jest długi i po angielsku, modelowi wystarczą nazwy
        parametry = ", ".join(str(b["loc"][0]) for b in wyjatek.errors())
        blad = f"niepoprawne parametry: {parametry}"
        wymagane = ", ".join(WYMAGANE_PARAMETRY[nazwa])
        wynik = {
            "blad": blad,
            "co_zrobic": f"Popraw parametry i wywołaj narzędzie jeszcze raz. Wymagane: {wymagane}.",
        }
    except ValueError as wyjatek:
        # Np. nieznane miejsce. Model powinien wyjaśnić to użytkownikowi.
        blad = str(wyjatek)
        wynik = {"blad": blad}

    kroki.append({"narzedzie": nazwa, "argumenty": argumenty, "blad": blad})
    return wynik


def _skrot_dla_modelu(wynik: dict) -> str:
    # Geometria jest potrzebna mapie, a nie modelowi. Im krótszy tekst,
    # tym szybsza odpowiedź, dlatego z GeoJSON zostawiamy same nazwy.
    if wynik.get("type") == "FeatureCollection":
        nazwy = {}
        for obiekt in wynik["features"]:
            dane = obiekt["properties"]
            nazwy.setdefault(dane["warstwa"], []).append(dane["nazwa"])
        wynik = nazwy
    return json.dumps(wynik, ensure_ascii=False)


def _wynik(tekst: str, kroki: list[dict], obiekty: list[dict]) -> dict:
    geojson = {"type": "FeatureCollection", "features": obiekty} if obiekty else None
    return {
        "odpowiedz": tekst or "Nie udało się przygotować odpowiedzi.",
        "kroki": kroki,
        "geojson": geojson,
    }


def main():
    print(f"Model: {MODEL}")
    print("Zadaj pytanie agentowi (pusta linia kończy program)")

    while pytanie := input("> ").strip():
        start = time.perf_counter()
        try:
            wynik = odpowiedz_na_pytanie(pytanie)
        except (ConnectionError, ollama.ResponseError) as blad:
            print(f"Nie udało się połączyć z modelem: {blad}\n")
            continue
        czas = time.perf_counter() - start

        for numer, krok in enumerate(wynik["kroki"], start=1):
            stan = f"błąd: {krok['blad']}" if krok["blad"] else "ok"
            print(f"  {numer}. {krok['narzedzie']}({krok['argumenty']}) - {stan}")
        print(wynik["odpowiedz"])
        if wynik["geojson"]:
            print(f"(obiektów na mapę: {len(wynik['geojson']['features'])})")
        print(f"(czas: {czas:.1f} s)\n")


if __name__ == "__main__":
    main()
