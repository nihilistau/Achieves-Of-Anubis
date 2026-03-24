# Developer Log: The Making of Scarab of Ra

**A living history of the project's evolution, decisions, and milestones.**

---

## Entry 9: The Content & Intelligence Overhaul (Mar 24, 2026)

**Topic**: Sprint 1-3 — From Architecture to Atmosphere

The codebase had world-class architecture but hollow gameplay. Rule-based templates produced "The party cautiously advances north" on every move. Five item types, four enemy archetypes, no working spells. The lore DB was poisoned with 24 junk entries ("Boring rock 0-4", "Legendary Test Sword"). This sprint bridged the gap.

**Sprint 1 — Game Content**:
- Purged lore_db.json: removed all junk, added 17 rich entries covering all 5 dungeon levels, enemy bestiary, items, curse mechanics, and a Scientific Horror tone guide.
- **Curse Phase system**: Three escalating phases (Whispers → Stalking → Convergence) based on turn count. Injected into all narrative context — council agents, rule-based templates, and API state responses.
- **5 enemy archetypes**: Cobra Sentinel (guaranteed venom), Shadow (mana drain), Tomb Scorpion (paralysis swarms), Hollow One (deep level tank), The Mummy (invincible herder, now activates at Curse Phase 2 instead of turn 50).
- **Level-themed loot tables**: Oil Flasks and Chalk on L1, Papyrus Fragments and Antidotes on L2, Obsidian Blades on L3, Ankh of Warding on L4.
- **Spell system**: 4 spells with real mechanical effects — Fireball (15 mana, AoE 20 damage), Heal (10 mana, +20 HP), Light (5 mana, illumination), Shield (8 mana, halves next hit). All mana-gated.
- **Consumables**: `use` action for potions, food, drink, antidotes with stat restoration and inventory slot clearing.
- **Paralysis mechanic**: Scorpion stings skip movement turns.

**Sprint 2 — Agent Pipeline**:
- **Evaluator feedback loop**: If narrative scores below 0.6, the pipeline retries once with evaluator notes fed back to the Proposer as refinement context.
- **Enhanced Judge prompt**: Embeds a 6-point quality checklist (tone, lore accuracy, atmosphere, 20-80 word length, action clarity, character voice).
- **RAG context to all agents**: Proposer, Critic, and Judge all receive lore context (was Critic-only).

**Sprint 3 — Polish**:
- **Level-themed map generation**: L1 sparse (antechamber), L2 horizontal corridors (gallery), L3 dense maze (claustrophobic), L4 symmetric (ceremonial), L5 minimal with central ring (cavern).
- **12 phase-sensitive movement templates**: Narrative varies by curse phase — clinical precision in Phase 1, creeping dread in Phase 2, geometric horror in Phase 3.
- **`/api/admin/logs` endpoint**: Feeds the admin panel's polling loop with paginated agent events.
- **Removed duplicate `/api/health`**: Kept the comprehensive one with service telemetry.

**Result**: 90/90 tests pass (53 in test_audit_fixes.py alone, covering all new mechanics). The game now has genuine atmosphere, tactical depth, and a self-correcting narrative pipeline.

---

## Entry 8: The Great Engine Modularisation (Mar 19, 2026)

**Topic**: Hard Engine Refactor — 5 Subsystem Modules

`scarab_engine.py` had grown to 832 lines with combat, movement, inventory, echo, and character logic all in one class. We extracted each system into its own module using the Python **mixin pattern**:

| Module | System | Methods Owned |
| --- | --- | --- |
| `combat.py` | `CombatSystem` | enemy AI, attack resolution, survival ticks |
| `echo.py` | `EchoSystem` | `_record_echo`, `_check_echoes` |
| `movement.py` | `MovementSystem` | `move()`, exit handling, auto-pickup |
| `inventory.py` | `InventorySystem` | pickup, drop, swap, equip |
| `characters.py` | `CharacterSystem` | `update_character`, `recruit_member` |

`ScarabOfRaGame` is now a **thin coordinator** (~270 lines) that inherits all 5 mixins. Each subsystem can be tested and extended in isolation — exactly what we need for Phase 5's Builder/Architect agents.

As part of this, `lore.py` was also overhauled:
- `add_entry()` now accepts `LoreEntry` objects, positional args, AND keyword args (`title=`) — required because `_record_echo()` builds `LoreEntry` objects directly.
- `retrieve()` now accepts both `top_k=` and `limit=` (backward compat).
- **Token eviction** added: 500-entry cap. Oldest unprotected entries (echoes, transient lore) are evicted first. Core lore (history, bestiary, spells) is never dropped.

**Result**: 36/37 tests pass. One pre-existing flaky RNG test (`test_map_generation_level_1`) remains — it depends on probabilistic map gen producing ≥ 2 enemies and is not a new regression.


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

## Entry 6: The WebSocket Upgrade (Mar 18, 2026)

**Topic**: HTTP Polling → Full-Duplex Streams

The mobile.html was unplayable. Every player action was a full HTTP POST → JSON response → manual state re-fetch. You'd tap the D-pad four times and the map would stutter-catch-up three seconds later.

We upgraded `ws_manager.py` from a simple broadcaster to a **bidirectional message router**. It now supports handler registration via `ws_manager.on("action", handler)`, auto-cleanup of broken connections, ping/pong heartbeats, and JSON validation with error responses.

The `/ws/game` endpoint now processes incoming player actions directly over WebSocket, routing them through the GameMaster agent and broadcasting state updates to all clients. Both frontends use `sendViaWS()` which checks `ws.readyState` and falls back to HTTP POST if the socket is down.

Phase 3 done. Phase 4 next: Piper TTS, ComfyUI, and the Echo System.

## Entry 7: Phase 4 Complete — The Tomb Gains a Voice (Mar 19, 2026)

**Topic**: Piper TTS, ComfyUI Hardening, and Persistent Echoes

Picked up three features in parallel today.

**Piper TTS**: The old `VoiceAgent` imported `from piper.voice import PiperVoice` — which crashed on startup because the Python package isn't installed. Built `piper_generator.py`, a subprocess wrapper that uses four strategies to locate the Piper binary (explicit arg, env var, co-located with models dir, PATH). If it can't find one, it returns `None` and the system keeps running. No crashes. The `VoiceAgent` now has both `__call__` (sync, for `run_in_executor`) and `async reply`.

**ComfyUI**: `ImageGenerator.__init__` was connecting a WebSocket immediately — so if ComfyUI was offline at startup, the whole FastAPI process failed to initialise. Moved the connection to `_ensure_connected()`, called lazily on first `generate()`. Also fixed `ImageGenAgent` to return `metadata["image_file"]` (the key `app.py` checks) instead of burying the path in `.content`.

**Echo System**: The combat-death Echo code was 30-line inline try/except block. Extracted `_record_echo()` as a proper method. It now: (1) writes a `LoreEntry` to the RAG database tagged `player_echo`, (2) places a 💀 corpse `Item` in `ground_items` at the death position for future runs to loot. Starvation and poison deaths now also call `_record_echo()`. Added `_check_echoes()`, called after every move, which queries the lore database for echoes near the current position and appends a one-sentence ghost message to the history log.

When you die by mummy, starving, or poison — you leave a mark. Future adventurers see your ghost as they walk past.

---

*Signed,*
*The Dev Team*

