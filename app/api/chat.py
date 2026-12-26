import os
from pathlib import Path

import ollama
from fastapi import APIRouter, HTTPException

from app.agent.agent import odpowiedz_na_pytanie
from app.schemas.chat import AgentStep, ChatRequest, ChatResponse

router = APIRouter()

PRZYKLAD = Path(__file__).parent / "chat_example.json"


def agent_wlaczony() -> bool:
    # Domyślnie agent jest wyłączony, bo nie każdy w zespole ma u siebie Ollamę
    return os.getenv("CHAT_USE_AGENT", "").lower() == "true"


# Zwykłe def zamiast async def: odpowiedź modelu trwa nawet minutę,
# a FastAPI uruchamia takie funkcje w osobnym wątku i nie blokuje innych zapytań
@router.post("/chat")
def chat(zapytanie: ChatRequest) -> ChatResponse:
    """Odpowiada na pytanie użytkownika.

    Gdy CHAT_USE_AGENT nie jest ustawione na true, zawsze zwraca tę samą
    przykładową odpowiedź, żeby można było budować frontend bez modelu.
    """
    if not agent_wlaczony():
        return ChatResponse.model_validate_json(PRZYKLAD.read_text(encoding="utf-8"))

    try:
        wynik = odpowiedz_na_pytanie(zapytanie.message)
    except ConnectionError as blad:
        raise HTTPException(503, "Model językowy jest niedostępny. Sprawdź, czy Ollama działa.") from blad
    except ollama.ResponseError as blad:
        # Najczęściej oznacza to, że model nie został pobrany
        raise HTTPException(503, f"Ollama zwróciła błąd: {blad.error}") from blad

    return ChatResponse(
        answer=wynik["odpowiedz"],
        steps=[
            AgentStep(tool=krok["narzedzie"], arguments=krok["argumenty"], error=krok["blad"])
            for krok in wynik["kroki"]
        ],
        geojson=wynik["geojson"],
    )
