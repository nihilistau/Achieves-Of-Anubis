# Scarab of Ra - Master Plan & Status

## Overview

This project is a decentralized, agentic roguelike game and AI assistant system spanning three tiers:

1. **The Beast**: Heavy compute server running Local LLMs (LM Studio) and ComfyUI.
2. **Hub**: The FastAPI backend orchestrating AgentScope.
3. **Edge**: The Vanilla JS/HTML Canvas interface (Mobile & Desktop).

*All configurations are centralized in `src/backend/config.py`.*

---

## The Roadmap

### Phase 1: Foundation (Completed)

- [x] Project Scaffolding & AgentScope Setup.
- [x] Basic Deterministic Engine (Movement, Stats).
- [x] Backend API (FastAPI) & Frontend Canvas.
- [x] Local LLM bridging (`127.0.0.1:1234`).

### Phase 2: Agents & Intelligence (Completed)

- [x] **GameMaster**: Routes game logic.
- [x] **Director**: Narrative generation using "Scientific Horror" tone.
- [x] **Critic / Evaluator**: Enforces lore accuracy and JSON output schemas.
- [x] **RAG Pipeline**: `seed_lore.py` for mass ingestion of markdown into the `LORE_MANAGER`.

### Phase 3: Infrastructure & Systems (Completed)

- [x] **Async Task Queue**: Implemented priority bidding system for agent tasks.
- [x] **Lore Ingestion API**: Created `/api/lore/ingest` for live NotebookLM drops.
- [x] **Centralized Config**: Eradicated all hardcoded IPs from the codebase.
- [x] **Agent Onboarding**: Created `docs/AGENT_ONBOARDING.md` for future LLM assistants.
- [x] **WebSockets**: Upgraded HTTP polling to full-duplex bidirectional WebSocket streams (actions + state + audio/visual push).

### Phase 4: Audio-Visual & World State (Completed)

- [x] **Piper TTS**: `piper_generator.py` subprocess wrapper + `VoiceAgent` rewritten. Graceful fallback when binary absent.
- [x] **ComfyUI Hardening**: `ImageGenAgent` lazy-init + correct metadata keys. `comfyui_generator.py` lazy WS connect, no crash at startup.
- [x] **The "Echo" System**: `_record_echo()` writes to lore DB + places corpse item. `_check_echoes()` surfaces ghosts on room entry. Starvation/poison deaths now also trigger echoes.

### Phase 5: Agentic Self-Modification (Long Term)

- [ ] **Builder Sandbox**: `Architect` and `Builder` agents that can propose Python code changes to add items/traps.
- [ ] **Automated Testing Suite**: `Evaluator` agent runs `pytest` on generated code before merging it into the active Engine.

---

## Technical Debt / Immediate TODOs for Agents

- **Engine Refactor**: `src/game/scarab_engine.py` needs better separation between Combat calculations and Movement calculations.
- **Token Optimization**: Implement an eviction strategy in `lore.py` so the context window doesn't bloat during 2-hour long play sessions.
