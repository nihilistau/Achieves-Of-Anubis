# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

RaConstruct is an AI-driven reimagining of the 1987 Macintosh game *Scarab of Ra*. It replaces rigid text parsing with a multi-agent LLM council for dynamic narrative generation. The entire stack runs locally — no cloud APIs.

## Commands

```bash
# Run all tests
pytest

# Run a single test file
pytest tests/test_engine.py

# Run a single test by name
pytest tests/test_engine.py -k "test_name"

# Start the server (PowerShell)
scripts/start.ps1

# Start the server directly
uvicorn src.backend.app:app --host 0.0.0.0 --port 8000

# Ingest lore into RAG vector DB
python scripts/seed_lore.py

# Benchmark the narrative council
python scripts/benchmark_council.py
```

## Architecture

### Hard/Soft Engine Split (Critical)

The codebase enforces a strict separation between deterministic game logic and AI narrative generation:

- **Hard Engine** (`src/game/`): Deterministic grid-based mechanics — movement, combat, inventory, map generation. **No AgentScope imports allowed here.** This code must be pure, testable game logic.
- **Soft Engine** (`src/agents/`, `src/framework/`): AI-powered narrative layer using AgentScope. Agents generate flavor text, validate rules via RAG, and produce voice/images.

### Agent Council Pipeline

Narrative text flows through a synchronous pipeline with self-correction:
```
Engine Event → Proposer (creative draft + RAG lore) → Critic (tone/lore check) → Judge (6-point quality rubric) → Evaluator (score)
                                                                                                                      ↓
                                                                                                              if score < 0.6: retry once with feedback
```

All agents receive RAG lore context. The Judge validates against: tone match, lore accuracy, atmosphere, length (20-80 words), action clarity, and character voice. Agents communicate via AgentScope `Msg` objects.

### Game Mechanics

- **Curse Phases**: Turn-based escalation — Whispers (0-15), Stalking (16-45), Convergence (46+). Affects narrative templates, enemy spawns, and council context.
- **Enemy Archetypes**: Cobra (guaranteed venom), Shadow (mana drain), Tomb Scorpion (paralysis swarms), Hollow One (deep level), The Mummy (invincible, herding).
- **Spell System**: 4 spells with mechanical effects — Fireball (AoE), Heal, Light, Shield. Mana-gated via `cast_spell()` in `combat.py`.
- **Consumables**: `use` action processes items (potions, antidotes, food/drink) with stat restoration.
- **Level Themes**: 5 named levels with distinct map generation algorithms and loot tables (The Antechamber → The Depths).

### Key Components

- **`src/backend/config.py`**: Centralized `cfg` singleton for all IPs, paths, and model settings. Never hardcode connection details.
- **`src/backend/app.py`**: FastAPI server bridging engine, agents, and frontend. 30+ endpoints plus WebSocket at `/ws/game`.
- **`src/framework/lore.py`**: Custom RAG vector store (`LoreManager`) with cosine similarity search. Max 500 entries with auto-eviction (protected tags: history, location, bestiary, spell, magic).
- **`src/framework/council.py`**: `ScarabCouncil` orchestrates multi-agent deliberation with evaluator feedback loop. Fallback chain: Multi-Agent → Single LLM → Rule-Based templates (phase-sensitive).
- **`src/game/scarab_engine.py`**: Core game state and controller. Uses mixin pattern importing from `combat.py`, `movement.py`, `inventory.py`, `echo.py`, `characters.py`. Includes curse phase tracking, spell processing, and consumable item usage.
- **`src/game/map_gen.py`**: Level-themed procedural generation with distinct wall algorithms, enemy spawn tables, and loot tables per level.

### Local AI Services

All AI services run locally and degrade gracefully when offline:
- **LLMs**: LM Studio (OpenAI-compatible API, configured in `cfg`)
- **Image Gen**: ComfyUI
- **TTS**: Piper TTS

### Data Layout

- `data/lore/lore_db.json` — Persistent RAG vector store
- `data/saves/` — Game save files (JSON)
- `data/session.db` — SQLite chat history and agent events
- `docs/lore/` — Source markdown files ingested into RAG. Do not edit without user approval.

### Frontend

Vanilla HTML/JS/CSS served as static files. WebSocket-first for real-time updates, HTTP endpoints as fallback.
- `/` — Desktop command center
- `/mobile.html` — Mobile field terminal

## Testing

pytest with `pythonpath = src` and `asyncio_mode = auto`. Tests cover engine mechanics, WebSocket lifecycle, RAG retrieval, council pipeline, API endpoints, and more.

## Key Rules

- All configuration goes through `src/backend/config.py` (`cfg` singleton) — no hardcoded IPs or paths
- `src/game/` must never import from AgentScope
- Lore files in `docs/lore/` are the source of truth for narrative content — read `docs/lore/narrative_craft.md` before modifying narrative rules
- The narrative tone is "Scientific Horror" set in 1920s Egypt archaeological exploration
