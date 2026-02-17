# Project Structure & Organization

**Where everything lives.**

---

## Root Directory
*   `docs/`: All documentation (Manuals, Design, API).
*   `scripts/`: Utility scripts (`last_once_over.py`, `start_server.py`).
*   `src/`: Source code.
*   `tests/`: Unit tests.
*   `data/`: Static data (lore, configs).

## Source Code (`src/`)

### `src/framework/` (The Generic AgentScope Layer)
*   `director.py`: The personality of the AI.
*   `scara_council.py`: The bridge between Engine and Agents.
*   `lore.py`: The RAG system manager.

### `src/game/` (The Specific Implementation)
*   `scarab_engine.py`: The core logic (movement, combat, stats).
*   `entities.py`: Monster and Item definitions. (Planned)
*   `map_gen.py`: Procedural generation algorithms. (Planned)

### `src/agents/` (The Agent Definitions)
*   `game_master.py`: The main orchestrator.
*   `image_gen.py`: ComfyUI integration.
*   `voice.py`: TTS integration.

### `src/backend/` (The API)
*   `app.py`: FastAPI application entry point.

---

## Key Files
*   `model_configs.json`: Configuration for LLM endpoints.
*   `requirements.txt`: Python dependencies.
*   `scripts/last_once_over.py`: **MUST RUN** before committing.
