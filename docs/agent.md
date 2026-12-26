# AI Agent

## Overview

The agent reads a user's command, picks one of the backend tools and runs it.
The language model runs locally through [Ollama](https://ollama.com).

- Module: `app/agent/`
- Tools (currently returning fixed test data): `app/agent/tools.py`
- Reading tool calls from model answers: `app/agent/wywolania.py`
- Model: `SpeakLeash/bielik-minitron-7B-v3.0-instruct:Q4_K_M` (Polish model with tool calling support)

## Running the model locally

1. Install Ollama: `winget install Ollama.Ollama` (or download it from ollama.com).
   An Ollama account is not needed.
2. Download the model:

   ```bash
   ollama pull SpeakLeash/bielik-minitron-7B-v3.0-instruct:Q4_K_M
   ```

3. Install the Python client in your local venv: `pip install ollama`
4. Ask the model a question (from the repo root):

   ```bash
   python -m app.agent.chat_test
   ```

The model needs about 5 GB of RAM. Without a dedicated GPU it runs on the CPU, so answers can take from several seconds to over a minute.

## Model comparison

`app/agent/porownanie_modeli.py` sends the same 10 commands with the tool list to each model
and checks whether the model chose the right tool, whether the call could be run, and how long it took:

```bash
ollama pull llama3.2:3b
python -m app.agent.porownanie_modeli
```

Results from 22.12.2026 (laptop with Intel i3-1215U, 16 GB RAM, no GPU):

| Model | Right tool | Right tool and valid arguments | Median time |
|---|---|---|---|
| Bielik-Minitron 7B | 8/10 | 8/10 | 16.9 s |
| Llama 3.2 3B | 8/10 | 8/10 | 5.6 s |

Notes:

- Bielik usually returns a correct call as plain JSON without the `<tool_call>` tags, so Ollama does not detect it (only 1 of 10 calls was detected). `wywolania.py` reads such calls from the text. The Bielik score was calculated from the saved answers after adding this.
- Both models sometimes skip `geokoduj` when the user gives a place name. Llama then made up wrong coordinates; Bielik filled in the correct ones for Warsaw from memory.
- Llama passes numbers as text (`"5"`), so the tools convert them to the right type.

Decision: Bielik is the main model, because it was made for Polish and its mistakes were less harmful. Llama 3.2 is the faster backup.
