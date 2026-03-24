# Scarab of Ra: Game Design Document

## Confidential Design Specs

---

## 1. Game Overview

**Genre**: First-Person Grid-Based Survival Horror / Roguelike.
**Setting**: Egypt, 1920s. The Great Pyramid of Ra.
**Core Loop**: Explore -> Scavenge -> Survive -> Descend.

---

## 2. The Hard Engine (Mechanics)

### 2.1 The Grid

The map is generated as a 2D array of `Sector` objects.

* **Coordinate System**: (x, y, z).
* **Sector Types**: `Corridor`, `Room`, `Alcove`, `Stairs`.
* **Connections**: N, S, E, W. Some connections are `Open`, `Door`, `LockedDoor`, or `Wall`.

### 2.2 Player Stats

The player manages a resource economy.

* **Health (HP)**: Max 100. Damage comes from Traps (10-20), Monsters (5-30), Hunger (1/turn if 0).
* **Oil**: Max 1000 units. Burns 1 unit per turn. 0 = Darkness (Sanity loss, hidden traps).
* **Food/Water**: Decrement every step. 0 = Damage.

### 2.3 The "Director" AI Integration

The Engine calculates the *result*, the AI generates the *text*.

* *Engine*: `Hit caused 5 damage. HP is 95.`
* *AI*: "The scorpion's tail grazes your arm! A thin line of blood wells up. (5 DMG)"

---

## 3. Entities & Monsters

Five distinct archetypes, spawned by level theme:

### 3.1 The Mummy (Boss — All Levels)

* **Behavior**: Stalking / Herding. Activates at Curse Phase 2 (turn 16).
* **Movement**: Moves toward player every turn. Cannot be killed (`is_invincible=True`).
* **Attack**: 100 damage + teleports player back to (0,0). Does not poison.
* **Design**: Does not chase. It herds — every encounter moves the party closer to the central chamber.

### 3.2 Cobra Sentinel (Levels 1-3)

* **Behavior**: Stationary sentinel. Attacks on adjacency.
* **Effect**: Guaranteed venom on hit (no RNG). Requires Antidote consumable to cure.
* **Scaling**: 15 HP on L1, 20 on L2, 25 on L3.

### 3.3 Shadow (Levels 3-5)

* **Behavior**: Drawn to living warmth. Exists only in deeper chambers.
* **Attack**: Drains mana in addition to HP damage.
* **Weakness**: Light spell suppresses (future: oil/lantern mechanic).

### 3.4 Tomb Scorpion (Levels 2-3)

* **Behavior**: Swarm — spawns 2-3 at once. Low HP, flanking tactics.
* **Effect**: 40% chance of paralysis on sting (skips next movement turn).
* **Scaling**: 12 HP on L2, 15 on L3.

### 3.5 Hollow One (Level 4)

* **Behavior**: Former priests, husk-like entities. High HP, high damage.
* **Stats**: 60 HP, 20 damage. Standard poison chance (25%).

---

## 4. Items

Level-themed loot tables ensure each floor feels distinct:

### 4.1 Level 1 — The Antechamber
Oil Flask, Torch, Dry Rations, Chalk, Waterskin. Survival basics.

### 4.2 Level 2 — The Hall of Records
Papyrus Fragment (lore), Antidote (cures cobra venom), Ink Pot, Ancient Coin, Oil Flask.

### 4.3 Level 3 — The Lower Sanctum
Obsidian Blade (melee +8), Electrum Ring (luck +3, magic +2), Blessed Amulet (luck +5), Antidote.

### 4.4 Level 4 — The Ceremonial Chamber
Crystal Phial (HP +40), Ankh of Warding (protection +10), Khopesh (melee +10).

### 4.5 Level 5 — The Depths
The Golden Scarab: Win condition. Unknown alloy. Pulses with sourceless warmth.

### 4.6 Common (All Levels)
Health Potion (HP +20), Mana Crystal (Mana +20).

### 4.7 Spells

| Spell | Mana | Effect |
|-------|------|--------|
| Fireball | 15 | 20 damage to all enemies within 3 tiles |
| Heal | 10 | Restores 20 HP to target party member |
| Light | 5 | Illuminates area (suppresses Shadows) |
| Shield | 8 | Halves damage from next incoming attack |

---

## 5. Technical Constraints

* **Turn Limit**: None, but resources are finite.
* **Memory**: The Game Master maintains a sliding window of the last 10 turns for context.
* **Determinism**: A seed must generate the exact same dungeon layout every time.

---

## 6. Architecture Goals

1. **Modularity**: New monsters can be added by defining a Python class in `src/game/monsters.py` AND a JSON description in `data/lore/monsters.json`.
2. **Web-First**: The frontend is Vanilla HTML/JS (Agentic Canvas). The backend is FastAPI. State is persistent (stored in SQLite/AgentLogger).

---

## 6. Edge & Remote Interface

### 6.1 Field Terminal (mobile.html)

A dedicated interface for smartphones and edge devices (9:16 aspect ratio).

* **Tactile D-Pad**: Optimized for thumb-based navigation.
* **Audio Feedback**: Low-latency synth bleeps for move/look actions (to compensate for lack of physical keys).
* **Haptic Engine**: Physical vibration (vibrate API) for encounter triggers.

### 6.2 Remote Mirroring (Beast Canyon)

Designed to run on localized high-compute hardware (the "Beast") and served to the edge.

* **LM Studio V1 Endpoint**: Uses standard OpenAI-compatible `/v1` for model logic.
* **Mirror Tunneling**: Leverages LM Studio 0.41's "Remote Mirror" or Cloudflare Tunnels to safely expose the `/mobile.html` endpoint to the public web.
* **Protocol**: HTTPS only for secure model access.
