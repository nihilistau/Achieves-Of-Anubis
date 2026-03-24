"""
Scarab of Ra - Game Engine
==========================

This module contains the core logic for the "Scarab of Ra" roguelike game.
It serves as the central "ground truth" for game state, handling:
1.  **Game State Management**: Tracking turn counts, player position, inventory, and party status.
2.  **World Generation**: Procedurally generating levels, walls, and item placement.
3.  **Action Processing**: Validating and executing player commands (movement, combat, interaction).
4.  **Serialization**: Saving and loading game state to/from JSON.

Architectural Note
------------------
This file represents the "Hard Engine". It is deterministic.
If this engine says a wall is at (3,3), then a wall is at (3,3), regardless of what
the LLM describes. The AgentScope "Soft Engine" (Council) consults this file
to generate flavor text, but it cannot override the physics defined here.

Classes:
    - `Item`: Represents a game item (weapon, consumable, etc.).
    - `Enemy`: Represents a hostile entity.
    - `NPC`: Represents a non-player character with dialog and a shop.
    - `Character`: Represents a player-controlled party member.
    - `GameState`: The data container for the current session.
    - `WorldGenerator`: Logic for creating procedural maps.
    - `ScarabOfRaGame`: The main controller class.
"""

from typing import List, Dict, Any, Tuple, Set, Optional
import random
import json
import os
import re
import uuid
from dataclasses import dataclass, field

# Import Narrative Council
# In the agentic framework, the Engine consults the Council for flavor text.
from framework.council import ScarabCouncil
from framework.rules_council import RulesCouncil

# Import Data Models & Map Gen
from .entities import Item, Enemy, NPC, Character
from .map_gen import WorldGenerator
from .events import GLOBAL_EVENT_BUS, GameEvent

# ---- System Mixins (modular subsystem extraction) ----
from .combat import CombatSystem        # Enemy AI, attack resolution, survival ticks
from .echo import EchoSystem            # Death recording + ghost surfacing
from .movement import MovementSystem    # Cardinal movement + turn loop
from .inventory import InventorySystem  # Pickup, drop, swap, equip
from .characters import CharacterSystem  # Party update + recruit

# ==========================================
# Section 1: Game State Container
# ==========================================



class GameState:
    """
    Holds the mutable state of a single game session.
    All transient game data lives here.
    """

    # Curse Phase thresholds (turn-based escalation)
    CURSE_PHASE_THRESHOLDS = {
        1: (0, "Whispers"),       # Turns 0-15: subtle wrongness
        2: (16, "Stalking"),      # Turns 16-45: active hunting
        3: (46, "Convergence"),   # Turns 46+: the tomb closes in
    }

    # Level names for narrative context
    LEVEL_NAMES = {
        1: "The Antechamber",
        2: "The Hall of Records",
        3: "The Lower Sanctum",
        4: "The Ceremonial Chamber",
        5: "The Depths",
    }

    def __init__(self):
        # Time & Progression
        self.turn_count = 0
        self.level = 1  # Current Dungeon Level
        
        # Spatial State
        self.player_pos: Tuple[int, int] = (0, 0)
        self.map_size: Tuple[int, int] = (10, 10)
        self.walls: Set[Tuple[int, int]] = set()
        self.exits: Set[Tuple[int, int]] = set() 
        self.ground_items: Dict[Tuple[int, int], Item] = {} 
        
        # Entities
        self.enemies: List[Enemy] = []
        self.npcs: List[NPC] = []
        
        # Player State
        self.party: List[Character] = []
        self.inventory: List[Optional[Item]] = [None] * 25 # Shared Party Inventory (Grid)
        self.gold = 100
        
        self._init_default_party()
        
        # Logs
        self.history: List[str] = [] # Action log for the frontend console
        self.game_over = False
        self.status = "RUNNING" # START, RUNNING, PAUSED, GAME_OVER

    def get_curse_phase(self) -> dict:
        """Return the current curse phase based on turn count.

        Returns:
            dict with 'phase' (int 1-3), 'name' (str), and 'turn' (int).
        """
        phase = 1
        name = "Whispers"
        for p, (threshold, p_name) in self.CURSE_PHASE_THRESHOLDS.items():
            if self.turn_count >= threshold:
                phase = p
                name = p_name
        return {"phase": phase, "name": name, "turn": self.turn_count}

    @property
    def level_name(self) -> str:
        """Human-readable name for the current dungeon level."""
        return self.LEVEL_NAMES.get(self.level, f"Level {self.level}")

    def _init_default_party(self):
        """Initializes the starting party members for a new game."""
        c1 = Character(name="Ra-Khet", char_class="Fighter", portrait="fighter.png", strength=15, melee=14, hp=120, max_hp=120)
        c2 = Character(name="Seraphina", char_class="Mage", portrait="mage.png", mana=100, max_mana=100, range_stat=8, strength=4)
        c3 = Character(name="Darian", char_class="Rogue", portrait="rogue.png", melee=12, range_stat=12, strength=8)
        c4 = Character(name="Thorne", char_class="Fighter", portrait="fighter.png", strength=14, hp=110, max_hp=110)
        
        # Starter Items
        self.inventory[0] = Item("Rusty Sword", "Weapon", "Old but sharp", "⚔️", {"melee": 2})
        self.inventory[1] = Item("Wooden Staff", "Weapon", "Focuses mana", "🪄", {"magic": 2})
        self.inventory[2] = Item("Bread", "Consumable", "Stale", "🍞", {"food": 10})
        
        self.party = [c1, c2, c3, c4]

    def to_dict(self) -> Dict[str, Any]:
        """Convert state to a dictionary for API responses."""
        return {
            "turn": self.turn_count,
            "level": self.level,
            "pos": self.player_pos,
            "walls": list(self.walls), # Sets are not JSON serializable
            "exits": list(self.exits),
            "ground_items": {str(k): vars(v) for k, v in self.ground_items.items()},
            "enemies": [vars(e) for e in self.enemies],
            "npcs": [n.to_dict() for n in self.npcs],
            "party": [p.to_dict() for p in self.party],
            "inventory": [(vars(i) if i else None) for i in self.inventory],
            "gold": self.gold,
            "history": self.history[-20:], # Only send recent history
            "map_size": self.map_size,
            "status": self.status,
            "game_over": self.game_over,
            "curse_phase": self.get_curse_phase(),
            "level_name": self.level_name,
        }
        
    def save_to_file(self, filename="autosave.json"):
        """Persist state to disk, validating against path traversal."""
        # Security: Validate filename to prevent directory traversal
        if not re.match(r"^[\w\-\.]+$", filename):
            raise ValueError("Invalid filename")
            
        save_dir = os.path.join(os.path.dirname(__file__), "..", "..", "data", "saves")
        if not os.path.exists(save_dir):
            os.makedirs(save_dir)
            
        data = self.to_dict()
        with open(os.path.join(save_dir, filename), "w") as f:
            json.dump(data, f, indent=2)
            
    def load_from_file(self, filename="autosave.json") -> bool:
        """Load state from disk, validating against path traversal."""
        # Security: Validate filename to prevent directory traversal
        if not re.match(r"^[\w\-\.]+$", filename):
            raise ValueError("Invalid filename")
            
        path = os.path.join(os.path.dirname(__file__), "..", "..", "data", "saves", filename)
        if not os.path.exists(path):
            return False
            
        with open(path, "r") as f:
            data = json.load(f)
            
        # Basic Scalar Types
        self.turn_count = data.get("turn", 0)
        self.level = data.get("level", 1)
        self.player_pos = tuple(data.get("pos", (0,0)))
        self.map_size = tuple(data.get("map_size", (10,10)))
        self.gold = data.get("gold", 100)
        self.history = data.get("history", [])
        self.status = data.get("status", "RUNNING")
        self.game_over = data.get("game_over", False)
        
        # Sets (Walls, Exits)
        self.walls = set(tuple(w) for w in data.get("walls", []))
        self.exits = set(tuple(e) for e in data.get("exits", []))
        
        # Ground Items (Dict Key Parsing)
        self.ground_items = {}
        for k, v in data.get("ground_items", {}).items():
            try:
                # Format is "(x, y)" or "x, y" -> parse to tuple
                coords = tuple(int(x) for x in k.replace("(", "").replace(")", "").split(","))
                self.ground_items[coords] = Item(**v)
            except (ValueError, TypeError):
                continue
        
        # Entities
        self.enemies = [Enemy(**e) for e in data.get("enemies", [])]
        
        self.npcs = []
        for n_data in data.get("npcs", []):
            shop_items = [Item(**i) for i in n_data.pop("shop_inventory", [])]
            npc = NPC(**n_data)
            npc.shop_inventory = shop_items
            self.npcs.append(npc)
            
        self.inventory = [(Item(**i) if i else None) for i in data.get("inventory", [])]
        
        # Reconstruct Party Members
        self.party = []
        for p_data in data.get("party", []):
            c = Character(
                name=p_data["name"],
                char_class=p_data["class"],
                portrait=p_data.get("portrait", "default.png"),
                age=p_data["identity"].get("age", 25),
                sex=p_data["identity"].get("sex", "Unknown"),
                alignment=p_data["identity"].get("alignment", "Neutral"),
                appearance=p_data["identity"].get("appearance", ""),
                backstory=p_data["identity"].get("backstory", ""),
                lineage=p_data["identity"].get("lineage", ""),
                personality=p_data["identity"].get("personality", []),
                likes=p_data["identity"].get("likes", []),
                dislikes=p_data["identity"].get("dislikes", [])
            )
            # Restore Stats
            stats = p_data.get("stats", {})
            c.hp = stats.get("hp", c.hp)
            c.max_hp = stats.get("max_hp", c.max_hp)
            c.mana = stats.get("mana", c.mana)
            c.max_mana = stats.get("max_mana", c.max_mana)
            c.strength = stats.get("strength", c.strength)
            c.melee = stats.get("melee", c.melee)
            c.range_stat = stats.get("range", c.range_stat)
            c.magic = stats.get("magic", c.magic)
            c.luck = stats.get("luck", c.luck)
            c.food = stats.get("food", c.food)
            c.drink = stats.get("drink", c.drink)

            # Restore status effects
            c.status_effects = p_data.get("status", [])

            # Restore equipment
            equip_data = p_data.get("equipment", {})
            for slot, item_data in equip_data.items():
                if item_data:
                    c.equipment[slot] = Item(**item_data)
                else:
                    c.equipment[slot] = None

            self.party.append(c)
            
        return True

# ==========================================
# ==========================================
# Section 3: Main Game Controller
# ==========================================

class ScarabOfRaGame(
    CombatSystem,
    EchoSystem,
    MovementSystem,
    InventorySystem,
    CharacterSystem,
):
    """
    The Facade Controller for the Scarab of Ra game.

    This class is intentionally thin — it is a pure coordinator that wires
    together the modular subsystems and exposes the public API used by the
    FastAPI backend.

    Subsystem modules (all in src/game/):
        combat.py     — CombatSystem    : enemy AI, attack resolution, survival ticks
        echo.py       — EchoSystem      : death recording, ghost surfacing
        movement.py   — MovementSystem  : cardinal movement + per-turn loop
        inventory.py  — InventorySystem : pickup, drop, swap, equip
        characters.py — CharacterSystem : party update + recruit

    Hard/Soft split:
        This file and all modules above are the "Hard Engine" — fully deterministic.
        The AgentScope Narrative Council lives in framework/council.py.
    """
    def __init__(self, director_agent=None, model_config=None, lore_path=None):
        # print("Initializing Game Engine...")
        self.state = GameState()
        self.generator = WorldGenerator(self.state.map_size)
        
        # Initialize the world
        w, e, i, en, np = self.generator.generate_level()
        self.state.walls = w
        self.state.exits = e
        self.state.ground_items = i
        self.state.enemies = en
        self.state.npcs = np
        
        # print(f"World generated with {len(self.state.walls)} walls, {len(self.state.exits)} exits.")
        
        # Initialize the Narrative Council (The Agents)
        self.council = ScarabCouncil(self.state, director_agent, model_config, lore_path)
        
        # Initialize the Rules Council
        self.rules_council = RulesCouncil(model_config) if model_config else None
        
    def reset_game(self):
        """Resets the game state for a new session."""
        self.state = GameState()
        self.generator = WorldGenerator(self.state.map_size)
        
        # Initialize the world
        w, e, i, en, np = self.generator.generate_level()
        self.state.walls = w
        self.state.exits = e
        self.state.ground_items = i
        self.state.enemies = en
        self.state.npcs = np
        
        # Update council reference
        if self.council:
            self.council.game_state = self.state
        
    # ---- Delegated to EchoSystem (src/game/echo.py) ----
    # _record_echo(character, cause, pos)  — write LoreEntry + place corpse item
    # _check_echoes(pos)                   — surface ghost messages into history

    # ---- Delegated to MovementSystem (src/game/movement.py) ----
    # move(direction)                      — full per-turn loop
    # _handle_exit(pos)                    — win check / level transition
    # _auto_pickup(pos)                    — Echo corpse loot + inventory slot

    # ---- Delegated to CombatSystem (src/game/combat.py) ----
    # _update_survival_stats()             — hunger/thirst/poison tick
    # _process_enemies()                   — enemy move + attack
    # _enemy_attack(enemy, player_pos)     — single enemy attack resolution
    # _move_enemy(enemy, player_pos)       — Manhattan pathfinding step
    # _dist(pos1, pos2)                    — Manhattan distance utility



    async def process_action_async(self, action: str) -> str:
        """
        Async version of process_action for API usage.
        Allows awaiting the Rules Council.
        """
        action = action.lower().strip()
        
        # Movement parsing
        if action.startswith("move "):
            direction = action.split(" ")[1]
            return self.move(direction)
        
        # Spellcasting — same as sync path but with async RulesCouncil
        if action.startswith("cast "):
            parts = action.replace("cast ", "").strip().split(" on ")
            spell = parts[0].strip()
            target_name = parts[1].strip() if len(parts) > 1 else None

            # 1. Hard Engine: apply mechanical effects
            mechanical_result = self.cast_spell(spell, target_name)

            # 2. Rules Council Adjudication (Async, optional enrichment)
            if hasattr(self, "rules_council") and self.rules_council:
                nearby = []
                for e in self.state.enemies:
                    if hasattr(self, "_dist") and self._dist(self.state.player_pos, e.pos) < 5:
                        nearby.append(vars(e))
                context = {
                    "caster": self.state.party[0].to_dict(),
                    "environment": "dungeon_corridor",
                    "nearby_enemies": nearby,
                }
                effects_dict = await self.rules_council.adjudicate_async(f"Cast {spell}", context)
                effects = effects_dict if isinstance(effects_dict, dict) else {}
                self.state.history.append(f"RULES: {effects.get('description', 'No additional ruling.')}")

            # 3. Narrative Council for flavor
            caster = self.state.party[0] if self.state.party else None
            curse = self.state.get_curse_phase()
            narrative = self.council.deliberate("cast", {
                "spell": spell,
                "character": caster,
                "effects": mechanical_result,
                "curse_phase": curse["phase"],
                "curse_name": curse["name"],
                "level_name": self.state.level_name,
            })
            combined = f"{mechanical_result} {narrative}"
            self.state.history.append(f"GM: {combined}")
            return combined
            
        # Inventory pickup
        if action in ["pickup", "get"]:
            return self.pickup_item()
            
        return "Unknown action."

    def process_action(self, action: str) -> str:
        """
        Central entry point for player commands.
        Parses raw text strings into game logic.

        Args:
            action (str): Raw input (e.g. "move north").

        Returns:
            str: Resulting narrative.
        """
        action = action.lower().strip()

        # Movement parsing
        if action.startswith("move "):
            direction = action.split(" ")[1]
            return self.move(direction)

        # Spellcasting — deterministic mechanics first, then narrative
        if action.startswith("cast "):
            parts = action.replace("cast ", "").strip().split(" on ")
            spell = parts[0].strip()
            target_name = parts[1].strip() if len(parts) > 1 else None

            # 1. Hard Engine: apply mechanical effects
            mechanical_result = self.cast_spell(spell, target_name)

            # 2. Narrative Council for flavor
            caster = self.state.party[0] if self.state.party else None
            curse = self.state.get_curse_phase()
            narrative = self.council.deliberate("cast", {
                "spell": spell,
                "character": caster,
                "effects": mechanical_result,
                "curse_phase": curse["phase"],
                "curse_name": curse["name"],
                "level_name": self.state.level_name,
            })

            # Combine mechanical + narrative
            combined = f"{mechanical_result} {narrative}"
            self.state.history.append(f"GM: {combined}")
            return combined
            
        # Inventory pickup
        if action in ["pickup", "get"]:
            return self.pickup_item()

        # Use consumable from inventory: "use 0" or "use antidote"
        if action.startswith("use "):
            return self._use_item(action.replace("use ", "").strip())

        # Fallback
        return "Unknown action."

    def _use_item(self, identifier: str) -> str:
        """Use a consumable item from inventory by slot index or name."""
        item = None
        slot_idx = None

        # Try numeric slot first
        try:
            slot_idx = int(identifier)
            if 0 <= slot_idx < len(self.state.inventory):
                item = self.state.inventory[slot_idx]
        except ValueError:
            # Search by name
            for idx, inv_item in enumerate(self.state.inventory):
                if inv_item and identifier.lower() in inv_item.name.lower():
                    item = inv_item
                    slot_idx = idx
                    break

        if not item:
            return f"No item found: {identifier}"
        if item.type not in ("Consumable",):
            return f"{item.name} cannot be consumed."

        target = self.state.party[0] if self.state.party else None
        if not target:
            return "No one alive to use items."

        result = f"You use {item.name}."
        stats = item.stats or {}

        if stats.get("hp"):
            old_hp = target.hp
            target.hp = min(target.max_hp, target.hp + stats["hp"])
            result += f" {target.name} recovers {target.hp - old_hp} HP."
        if stats.get("mana"):
            old_mana = target.mana
            target.mana = min(target.max_mana, target.mana + stats["mana"])
            result += f" {target.name} recovers {target.mana - old_mana} mana."
        if stats.get("food"):
            target.food = min(100, target.food + stats["food"])
            result += f" Hunger eased."
        if stats.get("drink"):
            target.drink = min(100, target.drink + stats["drink"])
            result += f" Thirst quenched."
        if stats.get("cure_poison"):
            if "poisoned" in target.status_effects:
                target.status_effects.remove("poisoned")
                result += f" The poison recedes from {target.name}'s blood."
            else:
                result += " No poison to cure."

        self.state.inventory[slot_idx] = None
        self.state.history.append(f"ITEM: {result}")
        return result

    # ---- Delegated to InventorySystem (src/game/inventory.py) ----
    # pickup_item()                               — pick up item at player tile
    # drop_item(slot_index)                       — drop to ground (adjacent fallback)
    # swap_inventory(from_slot, to_slot)          — rearrange inventory grid
    # equip_item(char_name, slot_index, slot)     — equip to character slot

    # ---- Delegated to CharacterSystem (src/game/characters.py) ----
    # update_character(name, data)                — inject AI-generated identity
    # recruit_member(name, char_class)            — add party member + narrate
