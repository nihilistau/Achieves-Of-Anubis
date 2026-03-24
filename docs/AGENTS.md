# Agent Framework Documentation

## 1. Overview & AgentScope Fundamentals

The **Scarab of Ra** utilizes a high-compute multi-agent system (MAS) powered by **AgentScope**. This framework allows us to orchestrate "teams" of smaller, specialized models (e.g., Llama 3 8B, Qwen 2.5 7B) running concurrently on the **Beast Canyon** hardware, achieving high-fidelity narrative without the latency of a single massive LLM.

### Key AgentScope Concepts in RaConstruct

* **Message-Passing Architecture**: All agents communicate via structured `Msg` objects, maintaining a verifiable "paper trail" for the **Judge** agents.
* **Service & Ticket System**: Utilizes AgentScope's task-queueing to handle multiple concurrent narrative requests (e.g., background environment generation vs. active combat dialogue).
* **Model Diversity**: Different agents are assigned different model configurations (Beast-V1, Remote-Mirror) based on the task complexity.

## 2. Agent Teams & Hierarchies

We divide agent roles into specialized "Committees" or "Teams" to ensure quality and lore consistency.

### Team A: The "Story Writers" (Narrative Committee)

This team handles the subjective experience of the game. All agents receive RAG lore context and curse phase information.

1. **The Proposer (Creative)**: Generates two distinct narrative "Drafts" based on engine telemetry and retrieved lore context. On retry, receives evaluator feedback for targeted improvement.
    * *Personality*: Dramatic, descriptive, focus on sensory details (smell of ozone, obsidian texture).
2. **The Critic (Gatekeeper)**: Evaluates the drafts for "Scientific Horror" tone and logical consistency against lore.
    * *Personality*: Detached, logical, looking for "unearned" drama or flowery fluff.
3. **The Judge (Finalizer)**: Selects and refines the final text against a 6-point quality rubric: tone match, lore accuracy, atmosphere, length (20-80 words), action clarity, and character voice.
    * *Personality*: Master Narrator. Decisive and authoritative.
4. **The Evaluator (Quality Gate)**: Scores the Judge's output against a structured rubric. If `overall < 0.6` or `flag == true`, triggers one automatic retry with feedback notes passed back to the Proposer.
    * *Personality*: Analytical and precise. Not creative — purely evaluative.

### Team B: The "Lore & Rules" (Administrative Committee)

This team ensures the game doesn't "hallucinate" new mechanics or lore that contradict the source of truth (`lore.db`).

1. **The Lore Ingester**: Uses the **NotebookLM pipeline** outputs to populate the RAG memory.
2. **The Rules Validator (Evaluator)**: A specialized agent that "bids" on engine actions to ensure they follow the recorded game mechanics.
3. **The Oracle (RAG Expert)**: Specifically tuned for high-precision retrieval from the ChromaDB vector store.

---

## 3. RAG Memory & Source of Truth

Everything in the game is backed by the **Lore Database**.

* **Ingestion Pipeline**: Narrative research and world-building from NotebookLM is ingested into a local vector store.
* **Memory Tunnels**: Agents access this memory via AgentScope's retrieval services, ensuring that even if the base model "hallucinates" a monster, the **Evaluator** will flag it if it's not in the `lore.db`.

## The Narrative Council

* **File**: `src/framework/council.py`
* **Concept**: A central orchestrator that manages the conversation pipeline between the engine and the agent committee.

## 5. Further Architectural Reading

* **[DATA_AND_INGESTION.md]**: Details how `lore.db` is populated via the NotebookLM pipeline and used as the "RAG Memory" baseline truth.
* **[EVALUATION_AND_METRICS.md]**: Details how this agent loop is systematically benchmarked and monitored (TTFT, Success Rate, Concurrency).
* **[AGENTSCOPE_FUNDAMENTALS.md]**: A detailed breakdown of the internal prompt logic preventing model collapse via specialized personality roles.

## Interaction Flow

1. **Engine** calculates result: `Player moves to (3,4). Curse Phase: Stalking. Level: The Hall of Records.`
2. **Engine** sends context to **Council**: `{"event": "move", "pos": (3,4), "curse_phase": 2, "curse_name": "Stalking", "level_name": "The Hall of Records"}`
3. **Proposer** generates two options using RAG-retrieved lore about Level 2, the Hall of Records.
4. **Critic** checks options against lore accuracy and Scientific Horror tone.
5. **Judge** selects and refines against quality rubric (tone, atmosphere, length, clarity).
6. **Evaluator** scores the output. If score >= 0.6: accept. If < 0.6: retry with feedback.
7. **Engine** displays final narrative to user via WebSocket.

### Rule-Based Fallback

When no LLM is available, the council uses **phase-sensitive templates** — 12 movement descriptions that vary by curse phase, replacing the old static "The party cautiously advances north" with atmospheric text like:

- Phase 1: *"Moving north, the party notes the compass needle trembling. The stonework here predates the Dynasty."*
- Phase 2: *"They advance north. The shadows in the corners are too dark, too still — watching."*
- Phase 3: *"The party staggers north. The walls pulse with a rhythm like a heartbeat. The tomb is awake."*
