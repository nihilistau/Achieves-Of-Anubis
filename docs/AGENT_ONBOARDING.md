# 🤖 Agent Onboarding Manual: Scarab of Ra (RaConstruct)

**Classification:** System Prompt / Context Injection Document
**Target Audience:** Autonomous AI Agents, Coding Assistants, LLMs newly introduced to this codebase.

## ⚠️ CRITICAL DIRECTIVE FOR ALL AGENTS

If you are an AI agent reading this, **STOP AND READ CAREFULLY**. This is your master context document. You are operating in a highly complex, multi-agent narrative game engine. Making assumptions about this codebase will break the system.

### 1. The Golden Rules

- **Do not hardcode IPs.** All configurations, API endpoints, and model settings are centralized in `src/backend/config.py` via the `cfg` singleton. Use it.
- **Do not break the AgentScope Pipeline.** The narrative generation is a synchronous pipeline (`Proposer -> Director -> Critic -> GameMaster -> Evaluator`). If you add a step, you must respect the message passing format (JSON strings parsed into dictionaries).
- **Run the tests before declaring success.** We have a dedicated evaluation system. Run `pytest` and `python scripts/benchmark_council.py` to ensure you haven't broken the LLM output schema.
- **Lore is Truth.** The RAG system (`docs/lore/`) dictates the game's reality. If you are modifying narrative rules, read `docs/lore/narrative_craft.md` first.

---

## 🏗️ System Architecture Overview

This project is a modern, AI-driven reimagining of the 1987 Macintosh classic *Scarab of Ra*. It replaces rigid text parsing with a dynamic, multi-agent LLM council.

### The Tech Stack

* **Backend:** Python 3.13, FastAPI, AgentScope (Multi-Agent Framework)
- **Frontend:** HTML5, Vanilla JS, CSS (Mobile-first, WebSocket driven)
- **AI Services (Local First):**
  - **LLMs:** LM Studio (bridged to `127.0.0.1:1234`), providing local models for agents.
  - **Image Gen:** ComfyUI (bridged to `127.0.0.1:8188`).
  - **TTS:** Piper TTS (local, rapid text-to-speech).
- **Data:** Custom RAG Vector Database (`LORE_MANAGER` in `src/framework/lore.py`).

### The Directory Structure

```text
/docs           # Master documentation (You are here. Read these!)
/docs/lore      # Markdown files ingested into the RAG system. DO NOT EDIT WITHOUT USER APPROVAL.
/scripts        # Utility scripts (e.g., seed_lore.py, start.ps1)
/src/backend    # FastAPI server (`app.py`), centralized config (`config.py`)
/src/agents     # AgentScope agent definitions (Director, Critic, GM, Evaluator, Voice, Image)
/src/framework  # Core systems: `lore.py` (RAG), `task_queue.py` (Async processing)
/src/game       # The deterministic game engine (`engine.py`, `state.py` - handles grid, items, HP)
/src/frontend   # Vanilla web interface (`mobile.html`, `app.js`)
/tests          # Pytest suite
/user           # Raw user-provided assets (flashcards, text dumps) - MUST be processed into /docs/lore
```

---

## 🧠 The Agent Council Pipeline (How Text is Generated)

When a player takes an action (e.g., "Move North"), it goes to `POST /api/game/action`. It is placed in the `NarrativeTaskQueue`.

1. **Deterministic Engine (`src/game/engine.py`):** Calculates the state change (Player moved North, took 2 damage from trap, Oil decreased by 5).
2. **Proposer Agent:** Reads the state change and proposes 3 draft narrative descriptions.
3. **Director Agent:** Pulls context from the `LORE_MANAGER` (RAG) to ensure tone (Scientific Horror). Rewrites the drafts into a cohesive narrative.
4. **Critic Agent:** Validates the Director's output against the lore (e.g., "Is the Mummy behaving correctly? Is the Egyptian mythology accurate?"). Fits it into a tight JSON schema.
5. **Game Master Agent:** The final orchestrator. Merges the deterministic state with the narrative, deciding what is shown to the user.
6. **Evaluator Agent (Async):** Scores the final output on tone, accuracy, and brevity (used for internal metrics, not shown to player).

---

## 📚 The Data Ingestion Pipeline (RAG)

If the user gives you raw text or CSV files and says "Add this to the lore," **DO NOT just dump it in the engine**.

1. **Format it:** Synthesize the raw data into highly structured Markdown files. Keep them concise. Store them in `docs/lore/`.
2. **Use Headers:** The ingestion script chunks data by Markdown headers (`##`, `###`). Make sure your documents are logically sectioned.
3. **Run the Seed Script:** You must execute `python scripts/seed_lore.py` to chunk the markdown, generate embeddings (via LM Studio), and save them to `data/lore/lore_db.json`.
4. **How Agents use it:** The `DirectorAgent` automatically queries `LORE_MANAGER.retrieve(query)` to pull relevant chunks into its context window.

---

## 🛠️ How to Contribute / Current State

If you are just joining this session, here is what you need to know:
- **The Backend is functional.** FastAPI serves the endpoints, LM Studio connects successfully.
- **Configuration is centralized.** If you need an API key or a path, import `cfg` from `src.backend.config`.
- **Do not use external APIs.** We want this to run locally on a laptop. If you suggest adding an OpenAI or Anthropic API key, you have failed.

### Common Tasks for New Agents

- **Debugging:** If the server fails to start, check `scripts/start.ps1`. Ensure LM Studio is running on `127.0.0.1:1234`.
- **Adding a Feature:** Write the deterministic logic in `src/game/`, expose it via `src/backend/app.py`, update the frontend JS, and ensure the Agent Council knows how to narrate it.
- **Refactoring:** If you touch agent logic, you must run the Evaluator pipeline to ensure you haven't broken the JSON output format.

**Agent Acknowledgment:** When engaging with the user after reading this document, do not repeat it to them. Just say "Onboarding complete. Awaiting orders."
