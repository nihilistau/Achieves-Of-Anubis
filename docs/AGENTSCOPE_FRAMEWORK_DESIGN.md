# AgentScope Game Framework: The Choreographed Dance
**Design Document & Manifesto**

**Version:** 1.0.0  
**Date:** February 17, 2026  
**Status:** Architecture Frozen  

---

## 1. Executive Summary

This document outlines the architectural philosophy behind the **AgentScope Game Framework**, a system designed to bridge the gap between traditional deterministic game engines and modern probabilistic Large Language Models (LLMs).

Unlike standard "AI Games" where the LLM is often a chaotic dungeon master making up rules on the fly, this framework enforces a strict **Separation of Powers**. It treats the relationship between Game Rules and Narrative Flavor as a "Choreographed Dance"—two partners moving in sync, but with distinct roles.

The Framework (Partner A) provides the physics, the math, and the boundaries. The Agents (Partner B) provide the soul, the description, and the improvisation.

---

## 2. Core Philosophy: The "Hard/Soft" Split

The central tenet of this framework is the **Hard/Soft Architecture**.

### 2.1 The Hard Engine (The Skeleton)
*   **Definition**: Deterministic code (Python).
*   **Responsibilities**:
    *   **Map Geometry**: Defines walls, doors, traps, and coordinates.
    *   **Entity Stats**: Tracks HP, Mana, Inventory, Hunger, Thirst.
    *   **Combat Logic**: Calculates hit probabilities, damage rolls, and status effects.
    *   **State Persistence**: Handles Save/Load functionality via JSON serialization.
*   **Rule**: "The Engine is God." If the Engine says a door is locked, no amount of persuasive prompting from an Agent can open it. This prevents "hallucinations" where players walk through walls or invent items that don't exist.

### 2.2 The Soft Engine (The Flesh)
*   **Definition**: Probabilistic Agents (AgentScope / LLMs).
*   **Responsibilities**:
    *   **Sensory Description**: Converts "You are at (3,4)" into "The ancient stone corridor stretches before you, smelling of decay."
    *   **NPC Dialogue**: Generates dynamic conversations based on personality traits.
    *   **Contextual Clues**: hints at hidden dangers or secrets based on Engine state.
    *   **Atmosphere and Pacing**: Adjusts the tension of the narrative based on game events.
*   **Rule**: "The Agent is the Bard." It cannot change the truth, but it decides how the truth is *felt* by the player.

---

## 3. The AgentScope Implementation

We utilize **AgentScope** to manage our "Team" of narrative agents. In a standard game, a single `print()` statement handles output. In our framework, a **Team** handles output.

### 3.1 The Narrative Council Pattern

Instead of a single LLM call, which can be erratic, we implement a **Council** pattern.

#### Roles:
1.  **The Director (Proposer)**
    *   *Archetype*: The Visionary.
    *   *Function*: Takes the raw data from the Hard Engine (`event: ATTACK, damage: 15`) and proposes a dramatic visualization (`"The blade bites deep into your shoulder!"`).
    *   *Memory*: Tracks "Tension" (0-100). High tension yields short, punchy sentences. Low tension yields Lovecraftian prose.

2.  **The Historian (Critic)**
    *   *Archetype*: The Pedant.
    *   *Function*: Consults the **Lore Database** (RAG). If the Director tries to introduce a "Smartphone" into a 1920s setting, the Historian vetoes it.
    *   *Mechanism*: Retrieval Augmented Generation (RAG) against `data/lore/`.

3.  **The Editor (Judge)**
    *   *Archetype*: The Pragmatist.
    *   *Function*: Formats the final output for the client (CLI/Web). Ensures length constraints and readability.

### 3.2 Agent Communication Flow

```mermaid
sequenceDiagram
    participant Player
    participant Engine (Hard)
    participant Council (Soft)
    participant Director
    participant LoreDB

    Player->>Engine: "Move North"
    Engine->>Engine: Validate Move (Collision Check)
    Engine->>Engine: Update Position (3,4) -> (3,3)
    Engine->>Council: Signal {Event: Move, Biome: Crypt, Pos: 3,3}
    
    rect rgb(240, 240, 240)
        Note over Council: The "Dance" Begins
        Council->>LoreDB: Query "Crypt Atmosphere"
        LoreDB-->>Council: "Smell of myrrh and dust."
        Council->>Director: Prompt(Event + Lore + Tension)
        Director-->>Council: "The air grows thick with myrrh..."
    end
    
    Council-->>Engine: Narrative String
    Engine-->>Player: Display State + Narrative
```

---

## 4. Framework Components

This section defines the reusable parts of the **AgentScope Game Framework** (Project 1) vs. the specific implementation **Scarab of Ra** (Project 2).

### 4.1 Reusable Framework (`src/framework/`)
*   **`AgentBase` Wrapper**: Standardized async/sync bridge for all agents.
*   **`Council` Class**: The generic orchestrator that can be subclassed for any game genre (Sci-Fi, Fantasy).
*   **`LoreManager`**: A plug-and-play RAG system for text files.
*   **`StateInterface`**: An abstract base class that any Game Engine must implement to talk to the Council.

### 4.2 Game Implementation (`src/game/`)
*   **`ScarabEngine`**: Implementation of `StateInterface` for a grid-based dungeon.
*   **`MummyAgent`**: A specific enemy AI.
*   **`DirectorPersona`**: The specific prompt engineering for the "1920s Archaeology" tone.

---

## 5. Technical Specifications

### 5.1 The Interface Contract
Communication between Hard and Soft engines follows a strict JSON schema.

**Input (Engine -> Council):**
```json
{
  "event_type": "move",
  "actor": {
    "name": "Professor Smith",
    "class": "Archaeologist",
    "hp": 85,
    "status": ["Fearful"]
  },
  "context": {
    "location": "Burial Chamber",
    "lighting": "Dim",
    "nearby_entities": ["Sarcophagus", "Rat"]
  }
}
```

**Output (Council -> Engine):**
```json
{
  "narrative": "You step into the chamber. The torchlight flickers across the golden face of the sarcophagus. A rat scurries into the darkness.",
  "suggested_bgm": "tension_low",
  "suggested_sfx": "rat_squeak"
}
```

### 5.2 Async/Sync Bridge
The Engine runs on a synchronous game loop (standard for Python games). AgentScope runs on `asyncio`.
*   **Challenge**: Calling async agents from sync code blocks the main thread.
*   **Solution**: The `NarrativeCouncil` implements a `_run_async` helper that creates a temporary event loop or attaches to the existing one, ensuring smooth execution without freezing the game logic.

### 5.3 Error Handling & Fallbacks
LLMs are unreliable. The Framework includes robust fallbacks:
1.  **Timeout**: If the Director takes > 3 seconds, the Engine proceeds with a default description ("You move North.").
2.  **Filter**: If the output contains banned words or breaks format, the `Editor` agent sanitizes it.
3.  **Circuit Breaker**: If the API is down, the system switches to `RuleBasedCouncil` (a deterministic template system) instantly.

---

## 6. Automated Testing & Balancing

Because the game logic is deterministic (Hard Engine), we can run **Headless Simulations**.

### 6.1 The "Monte Carlo" Gym
We can spawn 1,000 instances of the `ScarabEngine` and have a "Bot Player" (random inputs) run through them at 10,000x speed.
*   **Metric**: What % of players survive Level 1?
*   **Goal**: Tune monster damage and item drop rates based on data, not feelings.

### 6.2 The "Turing" Gym
We can take the logs from the Monte Carlo runs and feed them to the **Narrative Council** offline to batch-generate stories.
*   **Metric**: Semantic consistency.
*   **Goal**: Ensure the Director doesn't repeat phrases ("shivers down your spine") too often.

---

## 7. Security & Ethics

### 7.1 Data Privacy
*   **No PII**: The framework automatically scans for Personal Identifiable Information (PII) before logging.
*   **Secret Management**: All API keys are loaded via `python-dotenv` and never committed to version control.
*   **Sanitization**: User inputs are stripped of potential prompt injection attacks before reaching the Director agent.

### 7.2 Safety Rails
*   **Content Filtering**: The Editor agent is instructed to filter out extreme violence or inappropriate themes consistent with the game's rating.
*   **Hallucination Check**: The Historian agent cross-references all generated facts against the immutable Lore Database.

---

## 8. Future Roadmap

### Phase 1: The Foundation (Current)
*   Hard/Soft split established.
*   Single-node Council working.
*   Basic RAG for lore.

### Phase 2: The Expansion
*   **Agent-to-Agent Dialogue**: NPCs (Shopkeepers) becoming fully autonomous agents that negotiate prices based on the Director's "Tension" level.
*   **Procedural Quests**: The Engine generates a goal ("Find key"), the Director generates the "Why" ("The key is the heart of a lost prince").

### Phase 3: The Hive Mind
*   **Cloud Deployment**: Moving the Council to a scalable serverless architecture (AWS Lambda) so multiple players can query the Director simultaneously without lag.

---

## 9. Conclusion

The **AgentScope Game Framework** is not just a chatbot wrapper. It is a rigorous software architecture that acknowledges the limitations of LLMs (inconsistency) and leverages their strengths (creativity) by bounding them within a "Hard" simulation.

It is the future of interactive fiction: Infinite freedom, zero hallucinations.
