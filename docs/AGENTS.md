# Agent Framework Documentation

## Overview
The **Scarab of Ra** uses a multi-agent system (MAS) to generate dynamic narrative content on top of a deterministic rogue-like engine. This "Soft" (Narrative) vs. "Hard" (Engine) separation allows for rich storytelling without sacrificing game balance.

## Agent Roles

### 1. The Director (Proposer)
- **File**: `src/agents/director.py`
- **Responsibility**: Generates the initial description of an event.
- **Personality**: Detached, scientific, foreboding.
- **Mechanics**: 
  - Tracks a `tension` variable (0-100).
  - High tension = Short, punchy sentences.
  - Low tension = Flowery, atmospheric descriptions.
- **Input**: Raw Game Event (e.g., "Player moves North").
- **Output**: Narrative Text.

### 2. The Historian (Critic) - *Planned*
- **Responsibility**: Checks consistency against the `lore.db`.
- **Logic**: If the Director invents a "Laser Gun", the Historian rejects it because the setting is 1920s Archaeology.

### 3. The Editor (Judge) - *Planned*
- **Responsibility**: Final polish, formatting, and length constraints.
- **Logic**: Ensures text fits the UI window.

## The Narrative Council
- **File**: `src/agents/council.py`
- **Concept**: A central orchestrator that manages the conversation between the agents above.
- **Current State**: Currently simulates the full committee via a single "Chain of Thought" prompt sent to the Director to save latency and token costs.

## Interaction Flow
1. **Engine** calculates result: `Player moves to (3,4). It is a hallway.`
2. **Engine** sends context to **Council**: `{"event": "move", "pos": (3,4), "biome": "hallway"}`
3. **Council** constructs prompt:
   > "The player moved to a hallway. The tension is 45. Describe this."
4. **Director** responds:
   > "Your boots click on the obsidian floor. The hallway stretches into darkness, smelling of ozone."
5. **Engine** displays text to user.
