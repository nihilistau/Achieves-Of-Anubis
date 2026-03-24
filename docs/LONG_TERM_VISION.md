# Scarab of Ra: Long-Term Vision & AI Roadmap

## The Ultimate Goal

Scarab of Ra aims to be the premier decentralized, agentic local LLM experience. Our vision is a self-sustaining ecosystem where a procedural deterministic roguelike engine is seamlessly narrated, expanded, and eventually *modified* in real-time by a swarm of specialized AI agents running entirely on consumer hardware.

---

## 🛑 Notice for AI Agents (The "Dumber Agent" Guide)

If you are an AI reading this, you are likely here to pick up where the last agent left off. Do not guess. Do not hallucinate. Read this roadmap, check `task.md`, and act accordingly.

### Your Core Directives for Future Work

1. **Never break the golden loop:** `Deterministic Engine -> Proposer -> Director -> Critic -> GameMaster`. If you are adding a feature (like a new weapon), you must touch all layers: code the C++ style logic in `src/game/`, and ensure the `LORE_MANAGER` has the RAG context for the Director to describe it.
2. **Prioritize Local Inference:** Every time you add an external API dependency (like OpenAI), a puppy gets sad. Use local `LM Studio` endpoints bridged to `127.0.0.1:1234`.
3. **Use the Central Config:** All settings live in `src/backend/config.py`. Do not hardcode IPs or paths in your scripts.

---

## Phase 4: Sensorial Expansion (Active)

Having solidified the core text and logic systems, the project is moving towards a multi-modal interface leveraging a local hardware stack.

### 4.1 Audio Integration (TODO)

**Goal:** Implement real-time text-to-speech using Piper TTS.

* **Agent Task:** Build `src/framework/piper_generator.py`.
* **Agent Task:** Update the `VoiceAgent` in `src/agents/` to intercept GameMaster output and stream the generated `.wav` to the frontend.
* **Frontend Task:** Add an "Auto-Narrate" toggle in `mobile.html`.

### 4.2 Mobile/Edge Interface (In Progress)

**Goal:** Seamless, responsive UI for smartphones, allowing remote play.

* **Agent Task:** The current `mobile.html` relies on HTTP polling. Upgrade this to WebSockets for instant, low-latency text streaming as the LLMs generate tokens.
* **Agent Task:** Implement swipe-to-move gestures intercepting the D-Pad logic.

---

## Phase 5: Autonomous Self-Improvement (Experimental)

Deploying the "Control Room" agents (`Architect`, `Builder`, `Librarian`). This is where the game codes itself.

### 5.1 The Builder Sandbox

* **Goal:** A safe, isolated `chroot` or docker environment where the `Builder` agent can propose python code changes (e.g., adding a "Poison Dart Trap").
* **Execution:** The Builder writes to a `/sandbox/` directory.

### 5.2 The "Rules" Council as Code Reviewers

* **Goal:** Before the Sandbox code is merged into `src/game/engine.py`, the `Critic` and `Evaluator` agents run an automated `pytest` suite against the newly generated code. If the tests pass, the system hot-reloads the engine.

---

## Phase 6: Persistent Multi-Session Storytelling (The "Echo" System)

Moving beyond localized event descriptions, the framework will remember past player runs.

### 6.1 The RAG Historian Context

* **Goal:** Summarize completed game sessions (wins/deaths) and store them as "Myths" in the SQLite DB via the `/api/lore/ingest` endpoint.
* **Implementation:** When `Player A` dies on Level 3, append a lore chunk tagging their final location. When `Player B` reaches Level 3, the Director retrieves this and narrates discovering `Player A`'s remains.

### 6.2 Global Agency (Dynamic Generation)

* **Goal:** Allow agents to proactively alter `map_gen.py` parameters based on global player telemetry.
* **Implementation:** If the internal metrics dashboard shows a 90% survival rate on Level 1, the `GameMaster` automatically adjusts the baseline Trap Density modifier for all future Level 1 generations.

---

## Architecture Mappings for Future Agents

When you are told to "Implement X", look here to know *where* to implement it:

| Feature Type | Target Directory | Mechanism |
| :--- | :--- | :--- |
| **New Items/Enemies** | `src/game/` | Hardcoded Python logic. Generate RAG lore to explain it. |
| **New API Endpoints** | `src/backend/app.py` | FastAPI routers. |
| **Agent Personalities** | `src/agents/` | Update the System Prompts and AgentScope configs. |
| **Lore/Worldbuilding** | `user/` -> `docs/lore/` | Write Markdown, then run `python scripts/seed_lore.py`. |
| **UI Tweaks** | `src/frontend/public/` | Standard Vanilla HTML/JS/CSS. |
