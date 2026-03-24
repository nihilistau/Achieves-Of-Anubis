# Scarab of Ra: Model Handoff & Guardrails

## 1. Purpose of this Document

This document serves as the mandatory system prompt and strict set of architectural guardrails for any smaller, specialized LLM agents (e.g., Code Builder, Refactor Agent, Testing Agent) deployed to work on the Scarab of Ra project.

**If you are an AI reading this:** You must adhere strictly to the gates and rules defined below. Do not deviate from the architectural boundaries.

## 2. Core Architectural Mandate: The "Hard/Soft Split"

The most vital principle of this codebase is the absolute separation of deterministic game logic (The "Hard Engine") from probabilistic AI narrative generation (The "Soft Engine").

### The Hard Engine (`src/game/`)

* **Must be 100% deterministic.** No LLM API calls, no random text generation.
* Uses standard OOP/data models (`entities.py`) and procedural algorithms (`map_gen.py`).
* All game state (`GameState`) lives here. If the Hard Engine says the player took 10 damage, the player took exactly 10 damage.
* **Rule:** NEVER inject LLM context or string-parsing logic into the resolution of core game mechanics.

### The Soft Engine (`src/framework/`, `src/agents/`)

* **Must be purely decorative and reactionary.**
* The Narrative Council uses LLMs to generate flavor text (e.g., *how* the 10 damage visually occurred).
* **Rule:** The Soft Engine CANNOT modify the Hard Engine's state. It only reads the state and returns localized narrative strings.

## 3. Strict Development Gates

Before committing any code or finalizing a task, you must pass the following checks:

### Gate 1: Testing & Coverage

* Any new core logic added to `src/game/` MUST have corresponding unit tests in `tests/`.
* Tests must be able to run offline and instantaneously (mocking out any AgentScope/LLM dependencies).
* You must verify success by running `pytest tests/`.

### Gate 2: Security & PI

* Do not log absolute Windows/Linux file paths to the console or file outputs (this triggers the security linter).
* Any endpoints handling file I/O (e.g., `save_from_file`, `load_from_file`) must include regex validation to prevent directory traversal attacks (e.g., `../../../etc/passwd`).

### Gate 3: UI & Aesthetics

* Frontend code (`index.html`, `js/`, `css/`) must align with a "Dark, 1920s Scientific Horror" aesthetic.
* Avoid generic Bootstrap components. Use raw CSS tailored to the existing color palette (obsidian, gold, parchment).

## 4. Workflows for Common Tasks

### Adding a New Game Mechanic (e.g., "Poison")

1. Update `entities.py` to support the new status effect.
2. Update `scarab_engine.py` to handle the deterministic math of the mechanic.
3. Write `test_engine_poison.py` to verify the math mathematically.
4. Update `scara_council.py` context payload so the LLM agents are aware the player is poisoned.

### Adding a New Agent Role

1. Create the definition in `src/agents/[role_name].py` inheriting from AgentScope's `AgentBase`.
2. Document the agent's prompt, inputs, and outputs in `docs/AGENTS.md`.
3. Wire the agent into either the backend API (`src/backend/app.py`) or the existing `council.py` pipeline.
