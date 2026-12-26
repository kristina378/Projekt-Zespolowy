import pytest
from fastapi.testclient import TestClient

from app.api import chat
from app.main import app

client = TestClient(app)


@pytest.fixture(autouse=True)
def bez_agenta(monkeypatch):
    # Testy nie mogą zależeć od tego, co kto ma ustawione w swoim .env
    monkeypatch.delenv("CHAT_USE_AGENT", raising=False)


@pytest.fixture
def z_agentem(monkeypatch):
    monkeypatch.setenv("CHAT_USE_AGENT", "true")


def test_domyslnie_zwraca_przyklad():
    odpowiedz = client.post("/chat", json={"message": "Cokolwiek"})

    assert odpowiedz.status_code == 200
    dane = odpowiedz.json()
    assert set(dane) == {"answer", "steps", "geojson"}
    assert [krok["tool"] for krok in dane["steps"]] == ["geokoduj", "wyszukaj_obiekty"]
    assert len(dane["geojson"]["features"]) == 5


def test_pytanie_trafia_do_agenta(z_agentem, monkeypatch):
    pytania = []

    def udawany_agent(pytanie):
        pytania.append(pytanie)
        return {
            "odpowiedz": "Najlepiej o 15:00.",
            "kroki": [{"narzedzie": "geokoduj", "argumenty": {"nazwa_miejsca": "Toruń"}, "blad": None}],
            "geojson": None,
        }

    monkeypatch.setattr(chat, "odpowiedz_na_pytanie", udawany_agent)
    odpowiedz = client.post("/chat", json={"message": "Czy dziś biegać w Toruniu?"})

    assert pytania == ["Czy dziś biegać w Toruniu?"]
    assert odpowiedz.json() == {
        "answer": "Najlepiej o 15:00.",
        "steps": [{"tool": "geokoduj", "arguments": {"nazwa_miejsca": "Toruń"}, "error": None}],
        "geojson": None,
    }


def test_ollama_nie_dziala(z_agentem, monkeypatch):
    def agent_bez_polaczenia(pytanie):
        raise ConnectionError

    monkeypatch.setattr(chat, "odpowiedz_na_pytanie", agent_bez_polaczenia)
    odpowiedz = client.post("/chat", json={"message": "Czy biegać?"})

    assert odpowiedz.status_code == 503
    assert "Ollama" in odpowiedz.json()["detail"]


@pytest.mark.parametrize("tresc", [{}, {"message": ""}])
def test_brak_wiadomosci(tresc):
    assert client.post("/chat", json=tresc).status_code == 422
