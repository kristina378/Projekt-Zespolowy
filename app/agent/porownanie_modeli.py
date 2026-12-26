"""Porównanie modeli pod kątem wywoływania funkcji.

Każdy model dostaje te same polecenia i listę narzędzi agenta.
Sprawdzamy, czy wybiera właściwe narzędzie, czy podane parametry pozwalają
je uruchomić i ile czasu zajmuje odpowiedź.

Uruchomienie (z głównego folderu repo, przy działającej Ollamie):
    python -m app.agent.porownanie_modeli
"""

import time

import ollama

from app.agent.tools import OPISY_NARZEDZI, wywolaj_narzedzie
from app.agent.wywolania import odczytaj_wywolanie

MODELE = [
    "SpeakLeash/bielik-minitron-7B-v3.0-instruct:Q4_K_M",
    "llama3.2:3b",
]

INSTRUKCJA = (
    "Jesteś asystentem do analiz danych przestrzennych. "
    "Nie odpowiadaj z pamięci, zawsze wywołaj odpowiednie narzędzie. "
    "Jeśli użytkownik podał nazwę miejsca zamiast współrzędnych, "
    "najpierw wywołaj geokoduj. Nigdy nie zgaduj współrzędnych."
)

# Polecenie i narzędzie, które model powinien wywołać jako pierwsze.
# Ostatnie dwa nie podają współrzędnych, więc model musi zacząć od geokodowania.
POLECENIA = [
    ("Jakie są współrzędne Torunia?", "geokoduj"),
    ("Gdzie leży Bydgoszcz?", "geokoduj"),
    ("Znajdź parki w promieniu 5 km od punktu 53.01, 18.60", "wyszukaj_obiekty"),
    ("Pokaż lasy w promieniu 10 km od punktu 53.01, 18.60", "wyszukaj_obiekty"),
    ("Jakie rezerwaty przyrody są w promieniu 15 km od punktu 53.01, 18.60?", "wyszukaj_obiekty"),
    ("Czy warto teraz biegać w punkcie 53.01, 18.60?", "ocen_warunki_biegu"),
    ("O której dziś najlepiej pobiegać? Jestem w punkcie 53.01, 18.60", "ocen_warunki_biegu"),
    ("Mam alergię na brzozę. Czy w ciągu 6 godzin mogę pobiegać w punkcie 53.01, 18.60?", "ocen_warunki_biegu"),
    ("Znajdź parki w okolicy Torunia", "geokoduj"),
    ("Czy dziś jest dobry dzień na bieganie w Warszawie?", "geokoduj"),
]


def sprawdz_polecenie(model: str, polecenie: str, oczekiwane: str) -> tuple[bool, bool, float, str]:
    """Zwraca: czy wybrano dobre narzędzie, czy dało się je uruchomić, czas i krótki opis."""
    start = time.perf_counter()
    odpowiedz = ollama.chat(
        model=model,
        messages=[
            {"role": "system", "content": INSTRUKCJA},
            {"role": "user", "content": polecenie},
        ],
        tools=OPISY_NARZEDZI,
        # Temperatura 0, żeby przy kolejnych uruchomieniach wyniki były takie same
        options={"temperature": 0},
    )
    czas = time.perf_counter() - start

    wywolanie = odczytaj_wywolanie(odpowiedz.message)
    if wywolanie is None:
        # Model odpowiedział zwykłym tekstem. Pokazujemy go, żeby było wiadomo dlaczego.
        tekst = (odpowiedz.message.content or "").replace("\n", " ")
        return False, False, czas, f"brak wywołania, odpowiedź: {tekst[:300]!r}"

    nazwa, argumenty = wywolanie
    dobre_narzedzie = nazwa == oczekiwane

    # Model mógł wybrać dobrą funkcję, ale z błędnymi parametrami,
    # więc próbujemy ją naprawdę uruchomić
    try:
        wywolaj_narzedzie(nazwa, argumenty)
        dziala = True
    except Exception:
        dziala = False

    return dobre_narzedzie, dziala, czas, f"{nazwa}({argumenty})"


def porownaj():
    for model in MODELE:
        print(f"\n=== {model}")
        dobre = 0
        w_pelni_dobre = 0
        czasy = []

        # Wczytujemy model do pamięci przed pomiarem. Pierwsze polecenie i tak trwa
        # dłużej, bo model musi wtedy przetworzyć opisy wszystkich narzędzi.
        try:
            ollama.generate(model=model)
        except Exception as blad:
            print(f"Nie udało się wczytać modelu: {blad}")
            continue

        for polecenie, oczekiwane in POLECENIA:
            try:
                dobre_narzedzie, dziala, czas, opis = sprawdz_polecenie(model, polecenie, oczekiwane)
            except Exception as blad:
                # Np. model nie obsługuje narzędzi
                print(f"BŁĄD   {polecenie}\n       {blad}")
                continue

            dobre += dobre_narzedzie
            w_pelni_dobre += dobre_narzedzie and dziala
            czasy.append(czas)
            znak = "OK " if dobre_narzedzie and dziala else "ŹLE"
            print(f"{znak} {czas:5.1f} s  {polecenie}\n       -> {opis}")

        if czasy:
            sredni_czas = sum(czasy) / len(czasy)
            print(f"\nDobre narzędzie: {dobre}/{len(POLECENIA)}, "
                  f"dobre narzędzie i poprawne parametry: {w_pelni_dobre}/{len(POLECENIA)}, "
                  f"średni czas: {sredni_czas:.1f} s")


if __name__ == "__main__":
    porownaj()
