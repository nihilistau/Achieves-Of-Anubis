# Developer Log: The Making of Scarab of Ra

**A living history of the project's evolution, decisions, and milestones.**

---

## Entry 1: The Inception (Feb 15, 2026)
**Topic**: Why AgentScope?

We started with a simple idea: recreate the classic Mac game "Scarab of Ra" but with modern AI. The problem with most "AI Games" is they are *too* soft. You can convince the AI that you have a bazooka, and it believes you.

We needed a hybrid. A **Hard Engine** for rules (grid movement, hunger, thirst) and a **Soft Engine** for flavor. AgentScope was chosen because of its multi-agent capability. We don't want one schizophrenic AI trying to be the dungeon master, the monster, and the narrator. We want a team.

## Entry 2: The Hard/Soft Split (Feb 16, 2026)
**Topic**: Architecture Refactor

Initial prototypes were a mess. `engine.py` was trying to do everything. We decided to split the codebase:
*   `src/game/`: The "Hard" stuff. Pure Python. Deterministic.
*   `src/framework/`: The "Soft" stuff. AgentScope wrappers.

This allowed us to write unit tests for the game logic (`tests/test_engine.py`) without needing to pay for API calls. If the tests pass, the game works. The AI just describes *how* it works.

## Entry 3: The Council Pattern (Feb 17, 2026)
**Topic**: Solving the "Hallucination" Problem

We ran into an issue where the AI would describe a room with "a table full of food" when the Engine said the room was empty. This is fatal for a survival game.

We implemented the **Narrative Council**. The Game Master agent is now *constrained*. It receives a strict JSON payload from the engine: `{"room_type": "empty", "lighting": "dark"}`. It *must* base its description on this seed. It can add "cobwebs" or "dust" (flavor), but it cannot add "sandwiches" (mechanics).

## Entry 4: Security and Privacy (Feb 17, 2026)
**Topic**: The "Last Once-Over"

As we prepared for deployment, we realized we had hardcoded paths and potentially API keys scattered around. We built `scripts/last_once_over.py`.

It's a custom linter that:
1.  Greps for `sk-...` keys.
2.  Checks for my name ("User Name") to prevent PII leaks.
3.  Enforces the architecture: The Engine cannot import `agentscope`.

This script is now our gatekeeper. Nothing goes to production without passing the "Last Once-Over".

## Entry 5: The Future
**Topic**: What's Next?

We are looking at **Procedural Quests**. Can the Engine generate a random map, and the Agent generate a cohesive backstory for *why* that map exists? "The Cult of the Red Scorpion" one run, "The Lost Expedition" the next. Same geometry, different story.

---

*Signed,*
*The Dev Team*
