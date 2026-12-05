# Programowanie Zespołowe: Project

> Draft: the topic and scope are not final yet. This README will change.

## About

_TODO: one or two sentences on what the project does and who it is for._

## Tech stack

- Python 3 + [FastAPI](https://fastapi.tiangolo.com/)
- Uvicorn (ASGI server)

## Project structure

```
app/
  main.py      # FastAPI app entry point (/health)
  api/         # HTTP endpoints (routers)
  schemas/     # Pydantic request/response models
  sources/     # access to external data sources
  gis/         # geographic / map logic
  running/     # domain logic for running routes
  agent/       # agent / decision logic
tests/         # automated tests
docs/          # documentation, diagrams, notes
```

## Getting started (macOS / Linux)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Then open:

- http://localhost:8000/health should return `{"status": "ok"}`
- http://localhost:8000/docs for the auto-generated Swagger UI

## Workflow

- Don't push directly to `main`: create a branch (`feature/<short-name>`), push it, and open a pull request.
- After adding a dependency, run `pip freeze > requirements.txt` and commit it.

## Team

_TODO: names and roles._
