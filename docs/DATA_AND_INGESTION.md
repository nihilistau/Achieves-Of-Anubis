# Data, Ingestion, & RAG Pipeline

## Executive Summary

In the **Scarab of Ra** narrative engine, the LLM context window is ephemeral, but the **Vector Database is eternal**. This document outlines our data ingestion pipeline, built around `LORE_MANAGER`, and how "RAG Memory" operates as the absolute source of truth across all agent teams.

---

## 1. The Source of Truth: The RAG Database

The core principle for all Agentic operations is: **Agents are forbidden from hallucinating persistent facts.** If the lore isn't in the database, the Critic Agent will reject the output.

### 1.1 The `LORE_MANAGER` Singleton

Located in `src/framework/lore.py`, the `LORE_MANAGER` is a custom, in-memory vector database relying on `numpy` for cosine similarity.

* **Format**: All lore is encapsulated in `LoreEntry` dataclasses containing an ID, Title, Content, categorical Tags, and a 768-dimensional embedding.
* **Access**: Agents do not retain massive context windows. When the Director Agent needs to narrate a room, it queries `LORE_MANAGER.retrieve("Scarab Amulet, Hallways, Low Oil")` pulling the top 3 most relevant context chunks.
* **Embeddings**: Handled locally via **LM Studio** (e.g., using `nomic-embed-text-v1.5`).

---

## 2. The Ingestion Process: How to Add Lore

We utilize a structured ingestion pipeline. Raw data (from humans or LLM research like NotebookLM) is transformed into Markdown, and then sliced into database entries.

### 2.1 The Ingest Flow

1. **Create Source Documents**: Place your lore inside `docs/lore/` as `.md` files (e.g., `historical_context.md`, `duat_mythology.md`). Use Markdown Headers (`##`, `###`) to logically separate concepts.
2. **Flashcards**: Quick Q&A style lore can be placed in `user/flashcards.csv`.
3. **Execute the Seed Script**: Run the loader script.

   ```bash
   python scripts/seed_lore.py all
   ```

### 2.2 What `seed_lore.py` actually does

* It scans the designated directories.
* It uses regex to **chunk the markdown** at heading boundaries. If a section is too long (>1500 chars), it implements a sliding sub-chunking window.
* It requests vector embeddings for every chunk from the local LM Studio server.
* It saves the vectorized array to disk at `data/lore/lore_db.json`.

*(See `scripts/seed_lore.py` for exact implementation details.)*

---

## 3. Dynamic Runtime Ingestion (The NotebookLM Loop)

While static markdown fuels the base world, we also support API-driven ingestion during development via the `/api/lore/ingest` FastAPI endpoint.

**Use Case**:
When modifying the engine (e.g., adding a new Trap type to `map_gen.py`), an external tool (like NotebookLM or a coding agent) can generate the accompanying narrative lore and POST it directly to the engine.

**Example Payload to `POST /api/lore/ingest`**:

```json
{
  "title": "The Mercury Pool Trap",
  "content": "A shallow basin filled with liquid silver. It does not reflect the face, but the sins. Standing near it drains sanity.",
  "tags": ["trap", "environment", "sanity"]
}
```

*The endpoint automatically vectorizes this payload and hot-loads it into the active `LORE_MANAGER` memory.*

---

## 4. Persistent Multi-Session Memory (Echoes)

Because the vector database handles all state, the AI is capable of cross-session referencing via "Echoes".

**The Loop**:

1. Player 1 dies to the "Custodian" on level 4.
2. The GameMaster Agent serializes the death event and `/api/lore/ingest`s it with the tag `[player_echo]`.
3. Player 2 enters level 4 on the same seed. The Director Agent's RAG query hits the `[player_echo]` tag.
4. The Director seamlessly weaves the bloody remnants of Player 1's battle into Player 2's description, creating an immortal, shared universe.
