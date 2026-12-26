from typing import Any

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=1000, examples=["Czy dziś biegać w Toruniu?"])


class AgentStep(BaseModel):
    """Jedno narzędzie uruchomione przez agenta."""

    tool: str
    arguments: dict[str, Any]
    # Pusty (null), gdy krok się udał
    error: str | None = None


class ChatResponse(BaseModel):
    answer: str
    steps: list[AgentStep]
    # FeatureCollection z obiektami na mapę albo null, gdy nie ma czego pokazać
    geojson: dict[str, Any] | None = None
