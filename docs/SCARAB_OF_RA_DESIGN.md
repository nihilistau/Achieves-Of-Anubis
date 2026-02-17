# Scarab of Ra: Game Design Document

**Confidential Design Specs**

---

## 1. Game Overview
**Genre**: First-Person Grid-Based Survival Horror / Roguelike.
**Setting**: Egypt, 1920s. The Great Pyramid of Ra.
**Core Loop**: Explore -> Scavenge -> Survive -> Descend.

---

## 2. The Hard Engine (Mechanics)

### 2.1 The Grid
The map is generated as a 2D array of `Sector` objects.
*   **Coordinate System**: (x, y, z).
*   **Sector Types**: `Corridor`, `Room`, `Alcove`, `Stairs`.
*   **Connections**: N, S, E, W. Some connections are `Open`, `Door`, `LockedDoor`, or `Wall`.

### 2.2 Player Stats
The player manages a resource economy.
*   **Health (HP)**: Max 100. Damage comes from Traps (10-20), Monsters (5-30), Hunger (1/turn if 0).
*   **Oil**: Max 1000 units. Burns 1 unit per turn. 0 = Darkness (Sanity loss, hidden traps).
*   **Food/Water**: Decrement every step. 0 = Damage.

### 2.3 The "Director" AI Integration
The Engine calculates the *result*, the AI generates the *text*.
*   *Engine*: `Hit caused 5 damage. HP is 95.`
*   *AI*: "The scorpion's tail grazes your arm! A thin line of blood wells up. (5 DMG)"

---

## 3. Entities & Monsters

### 3.1 The Mummy
*   **Behavior**: Stalking.
*   **Movement**: Moves every 2nd turn. Passes through doors.
*   **Attack**: Touch causes `Curse` (Food depletes 2x faster).

### 3.2 The Cobra
*   **Behavior**: Stationary Trap.
*   **Trigger**: Entering the tile without `Search`.
*   **Effect**: Poison (1 HP damage per turn until Antidote).

### 3.3 The Lion (Spectral)
*   **Behavior**: Roams specific zones.
*   **Weakness**: Fear of Fire (Lantern must be ON).

---

## 4. Items

### 4.1 Tools
*   **Lantern**: Essential.
*   **Crowbar**: Forces open locked doors (50% success, noise attracts monsters).
*   **Chalk**: Mark walls (AI remembers marked locations).

### 4.2 Treasures
*   **The Golden Scarab**: Win condition. Found on Level 10.
*   **Canopic Jars**: Bonus score (XP).
*   **Papyri**: Lore fragments (fed to RAG system).

---

## 5. Technical Constraints
*   **Turn Limit**: None, but resources are finite.
*   **Memory**: The Game Master maintains a sliding window of the last 10 turns for context.
*   **Determinism**: A seed must generate the exact same dungeon layout every time.

---

## 6. Architecture Goals
1.  **Modularity**: New monsters can be added by defining a Python class in `src/game/monsters.py` AND a JSON description in `data/lore/monsters.json`.
2.  **Web-First**: The frontend is React. The backend is FastAPI. State is stateless between requests (stored in DB or Session).
