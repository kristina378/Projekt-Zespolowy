"""Odczytywanie z odpowiedzi modelu, które narzędzie chce wywołać."""

import json

# Bielik potrafi napisać promień_km zamiast promien_km, bo poprawia nazwy na polskie
BEZ_POLSKICH_ZNAKOW = str.maketrans("ąćęłńóśźż", "acelnoszz")


def odczytaj_wywolanie(wiadomosc) -> tuple[str, dict] | None:
    """Zwraca nazwę narzędzia i argumenty albo None, gdy model odpowiedział tekstem.

    `wiadomosc` to pole `message` z odpowiedzi Ollamy.
    """
    if wiadomosc.tool_calls:
        funkcja = wiadomosc.tool_calls[0].function
        return funkcja.name, _popraw_nazwy(funkcja.arguments)

    # Bielik zwykle zwraca poprawny JSON z wywołaniem, ale bez znaczników <tool_call>.
    # Ollama traktuje go wtedy jak zwykły tekst, więc musimy odczytać go sami.
    return _odczytaj_z_tekstu(wiadomosc.content or "")


def _odczytaj_z_tekstu(tekst: str) -> tuple[str, dict] | None:
    poczatek = tekst.find("{")
    if poczatek == -1:
        return None

    try:
        # raw_decode kończy na zamknięciu obiektu, więc tekst po nim nie przeszkadza
        dane, _ = json.JSONDecoder().raw_decode(tekst[poczatek:])
    except json.JSONDecodeError:
        return None

    nazwa = dane.get("name")
    argumenty = dane.get("arguments")
    if not isinstance(nazwa, str) or not isinstance(argumenty, dict):
        return None

    return nazwa, _popraw_nazwy(argumenty)


def _popraw_nazwy(argumenty: dict) -> dict:
    # Zmieniamy tylko nazwy parametrów, wartości (np. "Toruń") zostają bez zmian
    return {nazwa.translate(BEZ_POLSKICH_ZNAKOW): wartosc for nazwa, wartosc in argumenty.items()}
