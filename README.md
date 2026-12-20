# Programowanie Zespołowe: Project
 
> Draft: the topic and scope are not final yet. This README will change.
 
## About
 
_TODO: one or two sentences on what the project does and who it is for._
 
## Tech stack
 
- Python 3.13 + [FastAPI](https://fastapi.tiangolo.com/)
- Uvicorn (ASGI server)
- PostgreSQL 18 + PostGIS
- Docker (the latest version for your OS)
- pytest
 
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
docker/
  db/          # PostgreSQL + PostGIS image (Dockerfile, init SQL)
tests/         # automated tests
docs/          # documentation, diagrams, notes
```
 
## Requirements
 
- Git
- Docker Desktop (latest version for your OS)
- Windows: WSL2 backend (the default in Docker Desktop) and virtualization enabled in BIOS/UEFI
 
*Hint: Start Docker Desktop before you run anything*
 
## Getting started
 
```bash
git clone https://github.com/kristina378/Projekt-Zespolowy
cd Projekt-Zespolowy
docker compose up -d --build
```
 
***The first start will take a bit longer than the next ones***
 
Then open:
 
- http://localhost:8000/health should return `{"status": "ok"}`
- http://localhost:8000/docs for the auto-generated Swagger UI
 
## Editor setup (optional)
 
The app runs inside Docker, so you don't need a local Python environment to run it. Create one only so your editor (VS Code, PyCharm) recognizes the packages:
 
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```
 
*Hint: on Windows, activate the venv with: `.venv\Scripts\activate`*

## Testing
To run tests:
1) Run container:
`docker compose up -d --build` 

`--build` you do every time you do `git pull` or update **requirements.txt**

2) Run all tests:
`docker compose exec backend pytest -v`
a. To run a certain test:
`docker compose exec backend pytest tests/<file_name>.py -v`
3) To stop container:
`docker compose down`
*Optionally add `-v` to erase previous data from database*

***Make sure all tests pass before opening a pull request.***
 
## Working with DB
 
- to start/stop:
 
  ```bash
  docker compose up -d
  docker compose down
  ```
 
- to clear all data from the database and start it from the beginning:
 
  ```bash
  docker compose down -v
  ```
 
- connection through **psql**:
 
  ```bash
  docker compose exec db psql -U app -d app_data
  ```
 
  then type SQL in the psql shell (`\q` to exit)
 
- if you want, you can change the default values of username, password and database name in `.env` ***Don't forget to delete the data from the database with `docker compose down -v` and then start the container again***
 
*Hint: You can find an example `.env` file in `.env.example`*
 
## Troubleshooting
 
- "Cannot connect to the Docker daemon" → start Docker Desktop
- "port is already allocated" → something else uses 8000 or 5432 (e.g. a locally installed Postgres): stop it, or change the left side of `ports` in `docker-compose.yml`
- containers with random names and a `POSTGRES_PASSWORD` error → always start through compose, never the Run button in Docker Desktop
- the editor shows "import not found" → packages live in the container. Create a local `.venv` just for the editor (see [Editor setup](#editor-setup-optional)).
- changed values in `.env` have no effect → `docker compose down -v` (see `.env.example`)
 
## Workflow
 
- Don't push directly to `main`: create a branch with a prefix and a short description, e.g. `feature/<short-name>`:
  - `feature/` - new features (new functionality)
  - `fix/` - bug fixes
  - `chore/` - maintenance work that doesn't change what the app does
  - `docs/` - documentation
- Push it
- Open a pull request
- After adding a dependency, run `pip freeze > requirements.txt` and commit it. Teammates then run `docker compose up --build` to get it in their container.
 