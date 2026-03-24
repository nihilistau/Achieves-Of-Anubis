# Project Structure & Organization

**Where everything lives — current as of March 2026.**

*For setup instructions, see [README.md](../README.md). For the roadmap, see [PLAN.md](../PLAN.md).*

---

## Root Directory

```
RaConstruct/
├── docs/           All documentation
├── scripts/        Utility & maintenance scripts
├── src/            Source code (three-layer architecture)
├── tests/          Pytest test suite
├── data/           Runtime data (saves, lore DB, voice output, images)
├── workflows/      ComfyUI workflow JSON files
├── PLAN.md         Live roadmap
├── README.md       Quick-start guide
├── requirements.txt
└── pytest.ini      Test runner config (pythonpath=src, asyncio_mode=auto)
```

---

## Source Code (`src/`)

The codebase follows a strict **Hard / Soft** split:

| Layer | Location | Role |
|---|---|---|
| Hard Engine | `src/game/` | Deterministic rules, no LLM |
| Soft Agents | `src/agents/` | AgentScope wrappers |
| Framework | `src/framework/` | Shared infrastructure |
| API | `src/backend/` | FastAPI server |

---

### `src/game/` — The Hard Engine

Deterministic. **No AgentScope imports allowed here.**

| File | Purpose |
|---|---|
| [scarab_engine.py](../src/game/scarab_engine.py) | Main game controller — curse phases, spell processing, consumable usage, save/load |
| [combat.py](../src/game/combat.py) | `CombatSystem` mixin — enemy AI with archetype behaviors, spell system (`cast_spell`), shield mechanics |
| [movement.py](../src/game/movement.py) | `MovementSystem` mixin — cardinal movement, paralysis, curse phase context injection |
| [inventory.py](../src/game/inventory.py) | `InventorySystem` mixin — pickup, drop, swap, equip |
| [echo.py](../src/game/echo.py) | `EchoSystem` mixin — death recording + ghost surfacing |
| [characters.py](../src/game/characters.py) | `CharacterSystem` mixin — party update + recruit |
| [entities.py](../src/game/entities.py) | Data classes: `Item`, `Enemy`, `NPC`, `Character` |
| [map_gen.py](../src/game/map_gen.py) | Level-themed procedural generator — distinct wall algorithms, enemy spawn tables, loot tables per level |
| [events.py](../src/game/events.py) | Pub/sub event bus (`GLOBAL_EVENT_BUS`) |

### `src/framework/` — Shared Infrastructure

| File | Purpose |
|---|---|
| [ws_manager.py](../src/framework/ws_manager.py) | Bidirectional WebSocket manager with handler registration |
| [council.py](../src/framework/council.py) | `ScarabCouncil` — Proposer/Critic/Judge pipeline with evaluator feedback loop |
| [rules_council.py](../src/framework/rules_council.py) | `RulesCouncil` — LLM-adjudicated spell/action validation |
| [lore.py](../src/framework/lore.py) | `LoreManager` — RAG database, vector + keyword search, 500-entry eviction |
| [piper_generator.py](../src/framework/piper_generator.py) | Piper TTS subprocess wrapper (4-strategy binary discovery, graceful None fallback) |
| [comfyui_generator.py](../src/framework/comfyui_generator.py) | ComfyUI HTTP+WS client (lazy connect, no crash if offline) |
| [interfaces.py](../src/framework/interfaces.py) | Abstract base classes: `StateInterface` contract |
| [session_store.py](../src/framework/session_store.py) | SQLite storage for chat history, agent events, definitions |
| [task_queue.py](../src/framework/task_queue.py) | Async priority task queue with debouncing |

### `src/agents/` — The Soft Engine

| File | Purpose |
|---|---|
| [game_master.py](../src/agents/game_master.py) | Route requests to engine + council, coordinate full pipeline |
| [director.py](../src/agents/director.py) | Narrative personality — "Scientific Horror" tone |
| [council_agents.py](../src/agents/council_agents.py) | Proposer, Critic, Judge agents — Judge has 6-point quality rubric |
| [evaluator_agent.py](../src/agents/evaluator_agent.py) | Quality scoring against structured rubric, triggers retry on low scores |
| [voice.py](../src/agents/voice.py) | `VoiceAgent` — wraps `PiperGenerator`, `__call__` + `async reply` |
| [image_gen.py](../src/agents/image_gen.py) | `ImageGenAgent` — lazy-init ComfyUI, correct `metadata["image_file"]` |

### `src/backend/` — The API Layer

| File | Purpose |
|---|---|
| [app.py](../src/backend/app.py) | FastAPI app — REST endpoints + `/ws/game` WebSocket endpoint |
| [config.py](../src/backend/config.py) | Single source of truth for all config (`cfg.BEAST_API_BASE`, etc.) |

---

## Frontend (`src/frontend/public/`)

| File | Purpose |
|---|---|
| [index.html](../src/frontend/public/index.html) | Desktop game UI (canvas map, sidebars, inventory) |
| [mobile.html](../src/frontend/public/mobile.html) | Mobile touchpad UI |

Both use `sendViaWS()` for actions (WebSocket-first, HTTP fallback).

---

## Tests (`tests/`)

| File | Covers |
|---|---|
| `test_audit_fixes.py` | 53 tests: curse phases, spells, enemy archetypes, consumables, paralysis, level themes, equipment, save/load, combat |
| `test_engine.py` | Movement, combat, save/load, spells |
| `test_ws_manager.py` | WS lifecycle, routing, ping/pong, broadcast cleanup |
| `test_voice.py` | PiperGenerator synthesis (requires Piper binary) |
| `test_lore.py` | RAG retrieval |
| `test_council.py` | Narrative council pipeline |
| `test_poison.py` | Poison tick, enemy poison chance |
| `test_entities.py` | Data class serialization |
| `test_map_gen.py` | Level-themed procedural generation |
| `test_rules.py` | Rules council adjudication |
| `test_sandbox.py` | Code execution sandbox |
| `test_api.py` | FastAPI health/state endpoints |

Run all tests: `python -m pytest tests/ -v`

---

## Data (`data/`)

```
data/
├── lore/lore_db.json   Persistent RAG lore entries (max 500, auto-evicted)
├── saves/              Player save files (autosave.json, etc.)
├── voice/              Generated .wav files from Piper TTS
└── artifacts/          Generated images from ComfyUI
```

---

## Scripts (`scripts/`)

| Script | Purpose |
|---|---|
| `last_once_over.py` | **MUST RUN** before committing — scans for hardcoded IPs, PII, forbidden `agentscope` imports in `src/game/` |
| `seed_lore.py` | Bulk-ingest markdown files into the RAG lore database |
| `start_server.py` | Launch the FastAPI server |

---

## Key Conventions

1. **No AgentScope in `src/game/`** — `last_once_over.py` enforces this.
2. **All config in `src/backend/config.py`** — no hardcoded IPs or paths anywhere else.
3. **`LORE_MANAGER` is a singleton** — import via `from framework.lore import LORE_MANAGER`.
4. **WebSocket first** — all game actions go through `ws_manager`; HTTP endpoints are fallbacks.
5. **Graceful degradation** — Piper, ComfyUI, and LM Studio all fail silently when offline.
