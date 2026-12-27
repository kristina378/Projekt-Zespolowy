"""Narzędzia, z których korzysta agent.

Ocena warunków do biegania korzysta już z prawdziwej prognozy (moduł app/running).
Geokodowanie i wyszukiwanie obiektów zwracają na razie dane wpisane na sztywno,
później ich środek zostanie podmieniony na wywołania silnika GIS.

Model często podaje liczby jako tekst, np. "5" zamiast 5. Dekorator validate_call
z Pydantica zamienia je na właściwy typ, a gdy się nie da, zgłasza czytelny błąd.
"""

from itertools import groupby

from pydantic import validate_call

from app.running.cache import TTLCache, location_key
from app.running.conditions import merge_hourly
from app.running.open_meteo import OpenMeteoAPIError, get_air_quality, get_forecast
from app.running.scoring import score_hour

# Prognoza zmienia się mniej więcej co godzinę, więc przez pół godziny
# korzystamy z zapisanego wyniku zamiast pytać Open-Meteo od nowa
OCENY_CACHE = TTLCache(ttl_seconds=30 * 60)

# Współrzędne kilku miast do testów. Prawdziwe geokodowanie dojdzie w silniku GIS.
MIASTA = {
    "toruń": (53.0138, 18.5984),
    "bydgoszcz": (53.1235, 18.0084),
    "warszawa": (52.2297, 21.0122),
}

# Przykładowe obiekty w okolicy Torunia, pogrupowane według warstwy.
# Współrzędne są przybliżone, służą tylko do wyświetlenia punktów na mapie.
OBIEKTY = {
    "lasy": [
        ("Uroczysko Barbarka", 53.0480, 18.5450),
        ("Las Bielański", 53.0270, 18.5620),
    ],
    "parki": [
        ("Park Miejski na Bydgoskim Przedmieściu", 53.0180, 18.5830),
        ("Park Glazja", 53.0130, 18.6120),
        ("Park Tysiąclecia", 53.0200, 18.6280),
    ],
    "rezerwaty": [
        ("Rezerwat Kępa Bazarowa", 53.0060, 18.6160),
        ("Rezerwat Las Piwnicki", 53.0950, 18.5600),
    ],
}


@validate_call
def geokoduj(nazwa_miejsca: str) -> dict:
    """Zamienia nazwę miejsca na współrzędne."""
    # Model może podać nazwę z dużej litery albo ze spacją na końcu
    klucz = nazwa_miejsca.strip().lower()

    if klucz not in MIASTA:
        raise ValueError(f"Nie znam miejsca: {nazwa_miejsca}")

    lat, lon = MIASTA[klucz]
    return {"nazwa": nazwa_miejsca.strip(), "lat": lat, "lon": lon}


@validate_call
def wyszukaj_obiekty(warstwy: list[str] | str, lat: float, lon: float, promien_km: float = 5) -> dict:
    """Zwraca obiekty z wybranych warstw w zadanym promieniu.

    Przyjmuje kilka warstw naraz. Gdy trzeba było wywołać funkcję osobno dla lasów
    i parków, Bielik kończył po pierwszej warstwie i zapominał o drugiej.
    Wersja testowa ignoruje położenie i zawsze zwraca obiekty z Torunia.
    """
    # Przy jednej warstwie model może podać sam tekst zamiast listy
    if isinstance(warstwy, str):
        warstwy = [warstwy]

    # Wynik w formacie GeoJSON, bo w takim formacie mapa na frontendzie wyświetla warstwy.
    # Uwaga: GeoJSON zapisuje współrzędne w kolejności [długość, szerokość].
    obiekty = []
    for warstwa in warstwy:
        if warstwa not in OBIEKTY:
            raise ValueError(f"Nieznana warstwa: {warstwa}")

        for nazwa, obj_lat, obj_lon in OBIEKTY[warstwa]:
            obiekty.append({
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [obj_lon, obj_lat]},
                "properties": {"nazwa": nazwa, "warstwa": warstwa},
            })

    return {"type": "FeatureCollection", "features": obiekty}


@validate_call
def ocen_warunki_biegu(lat: float, lon: float, godziny: int = 12, alergie: list[str] | None = None) -> dict:
    """Ocenia warunki do biegania w skali 0–100 na najbliższe godziny.

    Ocenę liczy algorytm z modułu biegowego na podstawie prognozy z Open-Meteo.
    """
    # Model potrafi podać 0 albo 48 godzin, więc pilnujemy rozsądnego zakresu
    godziny = min(max(godziny, 1), 24)
    przedzialy = _polacz_godziny(_ocen_godziny(lat, lon, godziny))
    oceny = [p["ocena"] for p in przedzialy if p["ocena"] is not None]
    if not oceny:
        raise ValueError("Brak danych o powietrzu lub temperaturze, nie da się ocenić warunków")
    najlepsza_ocena = max(oceny)

    wynik = {
        "najlepsze_godziny": [p["godziny"] for p in przedzialy if p["ocena"] == najlepsza_ocena],
        "najlepsza_ocena": najlepsza_ocena,
        "prognoza": przedzialy,
    }
    if alergie:
        # Algorytm nie zna jeszcze profilu biegacza. Bez tej uwagi model mógłby
        # napisać alergikowi, że wszystko jest w porządku.
        wynik["uwaga"] = f"Ocena NIE uwzględnia pyłków ({', '.join(alergie)}). Powiedz o tym użytkownikowi."
    return wynik


def _ocen_godziny(lat: float, lon: float, godziny: int) -> list[dict]:
    klucz = (location_key(lat, lon), godziny)
    zapisane = OCENY_CACHE.get(klucz)
    if zapisane is not None:
        return zapisane

    try:
        prognoza = get_forecast(lat, lon, godziny)
        powietrze = get_air_quality(lat, lon, godziny)
    except OpenMeteoAPIError as blad:
        # Bez danych o powietrzu ocena wyszłaby zawyżona, więc wolimy nie dawać żadnej
        raise ValueError("Nie udało się pobrać prognozy z Open-Meteo") from blad

    ocenione = [score_hour(godzina) for godzina in merge_hourly(prognoza, powietrze)]
    if not ocenione:
        raise ValueError("Open-Meteo nie zwróciło żadnych godzin prognozy")

    OCENY_CACHE.put(klucz, ocenione)
    return ocenione


def _polacz_godziny(ocenione: list[dict]) -> list[dict]:
    """Łączy kolejne godziny z tą samą oceną i tymi samymi powodami w przedziały.

    Model dostaje krótszy tekst i widzi powody przy każdym przedziale. Gdy znał je
    tylko dla najlepszych godzin, spadek oceny wieczorem błędnie tłumaczył zimnem.
    """
    pierwszy_czas = ocenione[0]["time"]
    przedzialy = []

    for (ocena, powody), grupa in groupby(ocenione, key=lambda g: (g["score"], g["reasons"])):
        nazwy = [_nazwa_godziny(g["time"], pierwszy_czas) for g in grupa]
        przedzialy.append({
            "godziny": nazwy[0] if len(nazwy) == 1 else f"od {nazwy[0]} do {nazwy[-1]}",
            "ocena": ocena,
            "co_obniza_ocene": powody,
        })
    return przedzialy


def _nazwa_godziny(czas: str, pierwszy_czas: str) -> str:
    # Czas z Open-Meteo wygląda tak: 2026-12-26T15:00. Wieczorem prognoza zahacza
    # o następny dzień i sama godzina wprowadzałaby w błąd.
    dzien, godzina = czas.split("T")
    return godzina if dzien == pierwszy_czas.split("T")[0] else f"jutro {godzina}"


# Opisy narzędzi w formacie, który przyjmuje Ollama.
# Model na ich podstawie decyduje, którą funkcję wywołać i z jakimi parametrami,
# dlatego opisy muszą być jasne i konkretne.
#
# Zamiast lat i lon model podaje nazwę miejsca. Przy porównaniu modeli okazało się,
# że zdarza im się wymyślić współrzędne, więc na liczby zamienia ją dopiero nasz kod
# (zamien_miejsce_na_wspolrzedne).
OPISY_NARZEDZI = [
    {
        "type": "function",
        "function": {
            "name": "geokoduj",
            "description": "Zamienia nazwę miejscowości na współrzędne geograficzne.",
            "parameters": {
                "type": "object",
                "properties": {
                    "nazwa_miejsca": {"type": "string", "description": "Nazwa miejscowości w mianowniku, np. Toruń"},
                },
                "required": ["nazwa_miejsca"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "wyszukaj_obiekty",
            "description": "Wyszukuje lasy, parki i rezerwaty przyrody w okolicy podanej miejscowości.",
            "parameters": {
                "type": "object",
                "properties": {
                    "warstwy": {
                        "type": "array",
                        "items": {"type": "string", "enum": ["lasy", "parki", "rezerwaty"]},
                        "description": "Wszystkie rodzaje obiektów, o które pyta użytkownik, np. [\"lasy\", \"parki\"]",
                    },
                    "miejsce": {"type": "string", "description": "Nazwa miejscowości w mianowniku, np. Toruń"},
                    "promien_km": {"type": "number", "description": "Promień wyszukiwania w kilometrach, domyślnie 5"},
                },
                "required": ["warstwy", "miejsce"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "ocen_warunki_biegu",
            "description": "Ocenia w skali 0-100, czy w najbliższych godzinach warto biegać w danym miejscu, i wskazuje najlepsze godziny.",
            "parameters": {
                "type": "object",
                "properties": {
                    "miejsce": {"type": "string", "description": "Nazwa miejscowości w mianowniku, np. Toruń"},
                    "godziny": {"type": "integer", "description": "Na ile najbliższych godzin zrobić ocenę (1-24), domyślnie 12"},
                    "alergie": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Pyłki, na które użytkownik ma alergię, np. brzoza",
                    },
                },
                "required": ["miejsce"],
            },
        },
    },
]

# Po nazwie z odpowiedzi modelu znajdujemy właściwą funkcję
NARZEDZIA = {
    "geokoduj": geokoduj,
    "wyszukaj_obiekty": wyszukaj_obiekty,
    "ocen_warunki_biegu": ocen_warunki_biegu,
}


def zamien_miejsce_na_wspolrzedne(argumenty: dict) -> dict:
    """Zamienia parametr `miejsce` od modelu na lat i lon, których potrzebują funkcje."""
    argumenty = dict(argumenty)
    punkt = geokoduj(argumenty.pop("miejsce"))
    argumenty["lat"] = punkt["lat"]
    argumenty["lon"] = punkt["lon"]
    return argumenty


def wywolaj_narzedzie(nazwa: str, argumenty: dict) -> dict:
    """Uruchamia narzędzie wybrane przez model."""
    # Model może wymyślić funkcję, której nie ma, więc sprawdzamy to przed wywołaniem
    if nazwa not in NARZEDZIA:
        raise ValueError(f"Nieznane narzędzie: {nazwa}")

    return NARZEDZIA[nazwa](**argumenty)
