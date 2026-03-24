# AgentScope Fundamentals & Team Architecture

## Executive Summary

This document serves as the absolute guide to our implementation of **AgentScope**. To build an intelligent, reacting game world, we do not rely on a monolithic prompt. Instead, we deploy specialized "Teams" of agents, each with explicitly constrained roles, personalities, and evaluation metrics.

---

## 1. AgentScope Fundamentals

### What is AgentScope?

AgentScope is a multi-agent framework designed to simplify the orchestration of complex AI workflows. It provides:

1. **AgentBase**: The foundational class that wraps LLM API calls.
2. **Msg**: The standard message object format (`name`, `content`, `role`).
3. **Pipelines**: Structures for sequential (`Pipeline`), conditional (`IfElse`), or looping (`For`) agent execution.

### Our Abstraction: The `Council`

We wrap AgentScope's raw pipelines into our `NarrativeCouncil` (`src/framework/council.py`). The Game Engine never builds an AgentScope message directly; it calls `Council.deliberate()`, which handles the AgentScope async plumbing.

---

## 2. Team Structures

We organize our smaller models into highly specialized Teams to ensure quality, enforce rules, and maintain the 1920s Scientific Horror tone.

### 2.1 The Story Writers Team

Responsible for the prose, atmosphere, and sensory details outputted to the user.

* **Agent: The Director**
  * **Personality**: Foreboding, detached, highly observant of tension. Refers to the player indirectly.
  * **Role**: Generates the initial draft of the room description.
  * **System Instruction Example**: *"You are the Director. Describe the scene using short sentences. Emphasize shadows and smells. The current tension is 85/100."*

* **Agent: The Proposer**
  * **Personality**: Eccentric, highly creative.
  * **Role**: Generates two radically different atmospheric options (e.g., describing a mummy attack as 'clinical and surgical' vs 'brutal and chaotic').

### 2.2 The Rules and Lore Team

Responsible for maintaining the integrity of the Hard Engine's setting.

* **Agent: The Historian (Lore Writer)**
  * **Personality**: Pedantic, academic, obsessed with 1920s anachronisms and Egyptian mythology.
  * **Role**: Connects the RAG (`lore.db`) to the narrative. If the event is in the "Obsidian Crypt", the Historian ensures the prose mentions the black glass walls defined in the lore.

* **Agent: The Rules Lawyer**
  * **Personality**: Cold, mathematical, unforgiving.
  * **Role**: Cross-references narrative output against the `GameState`. If the Story Writer says *"You dodge the arrow,"* but the GameState says `damage: 5`, the Rules Lawyer rejects the text.

### 2.3 The Evaluators and Judges Team

Responsible for formatting, final selection, and quality control.

* **Agent: The Critic (Evaluator)**
  * **Role**: Takes the output of the Story and Lore teams and generates a JSON scorecard based on: `[Tone Match, Lore Accuracy, Length Constraint]`.
  
* **Agent: The Magistrate (Judge)**
  * **Role**: The final node before text hits the UI. Consumes the Critic's scorecard, selects the best draft, applies standard HTML/Markdown formatting (e.g., bolding damage numbers), and returns the final `Msg`.

---

## 3. Team Orchestration Topology

How these teams interact during a single turn (e.g., Player attacks Mummy).

```mermaid
graph TD
    subgraph Hard Engine
    A[Attack Roll: Hit, 15 DMG]
    end
    
    subgraph Story Writers Team
    B[Proposer A: Action Focus]
    C[Proposer B: Horror Focus]
    A --> B
    A --> C
    end
    
    subgraph Rules & Lore Team
    D[Rules Lawyer: Verify DMG]
    E[Historian: Add Lore]
    B --> D
    C --> D
    D --> E
    end
    
    subgraph Evaluators & Judges Team
    F[Critic: Scorecard Gen]
    G[Magistrate: Final UI Format]
    E --> F
    F --> G
    end
    
    G --> H[Frontend UI Display]
```

## 4. Agent Personalities via System Prompts

By isolating personalities into discrete agents, we prevent "Model Collapse" where a single prompt tries to be a rule-checker and a creative writer simultaneously, resulting in bland text.

* **The Creative Agents** run with `temperature: 0.8` to encourage varied vocabulary.
* **The Evaluator Agents** run with `temperature: 0.1` to ensure strict, logical adherence to the JSON scoring format.

---

## 5. Advanced Concepts: Concurrency & Beast-Link

To maximize the **Beast Canyon** hardware (RTX 2060, 12GB VRAM), we utilize several advanced orchestration patterns.

### 5.1 Ticket Bidding System (Concurrency)

We do not wait for one agent to finish before starting the next in all cases.

* **The Ticket**: For every engine event, a "Ticket" (Task ID) is generated.
* **Bidding**: Agents (Evaluators/Story Writers) "bid" on the ticket based on their specialized model's current load.
* **Parallel Ingest**: While the **Proposer** is generating text, the **Historian** is concurrently retrieving RAG context for the *next* likely turn (Speculative Retrieval).

### 5.2 Specular Ingest & Narrative "Specular"

Inspired by LM Studio's **Speculative Decoding**, we implement a "Specular Narrative" layer:

1. **Draft 0**: A tiny, ultra-fast model (e.g., Qwen-0.5B) generates a skeleton description in ~50ms.
2. **The Beast Refinement**: The 7B/8B "Beast" model uses this skeleton as a prefix/starting point to generate the high-fidelity final prose.
3. **Result**: Instant UI feedback followed by an "atmospheric bleed" of high-quality text.

### 5.3 Remote Mirroring & Tunnels

Using **LM Studio 0.41's Remote Mirror**, we project the Beast Canyon's internal `/v1` endpoint to the **Field Terminal** (mobile.html).

* **External Access**: Mobile devices reach the backend via a secure tunnel.
* **Latency Management**: The mobile client uses "Edge Polling" to minimize wait times during multi-agent deliberation.
* **Security**: All remote connections are proxied through a hardened FastAPI layer with path-sanitized logging.
