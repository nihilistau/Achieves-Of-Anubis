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
from framework.scara_council import NarrativeCouncil

# ==========================================
# Section 0: RPG Systems (Data Models)
# ==========================================

@dataclass
class Item:
    """
    Represents an item in the game world.
    
    Attributes:
        name (str): The display name of the item.
        type (str): Category (Weapon, Armor, Consumable, Tool, Artifact).
        description (str): Flavor text.
        icon (str): Emoji or asset reference for UI.
        stats (Dict[str, int]): Gameplay effects (e.g., {"melee": 5, "hp": 20}).
        id (str): Unique identifier.
    """
    name: str
    type: str
    description: str
    icon: str = "📦"
    stats: Dict[str, int] = field(default_factory=dict)
    id: str = field(default_factory=lambda: str(uuid.uuid4()))

@dataclass
class Enemy:
    """
    Represents a hostile entity in the dungeon.
    
    Attributes:
        id (str): Unique identifier.
        name (str): Display name (e.g., "Mummy").
        pos (Tuple[int, int]): Current (x, y) coordinates on the map.
        icon (str): Emoji or asset reference.
        state (str): AI state ("idle", "alert", "stalking").
        hp (int): Current health points.
    """
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = "Mummy"
    pos: Tuple[int, int] = (0, 0)
    icon: str = "🧟"
    state: str = "idle"
    hp: int = 50

@dataclass
class NPC:
    """
    Represents a friendly or neutral Non-Player Character.
    
    Attributes:
        id (str): Unique identifier.
        name (str): Display name (e.g., "Merchant").
        pos (Tuple[int, int]): Current (x, y) coordinates.
        icon (str): Emoji or asset reference.
        dialog (List[str]): List of lines the NPC can say.
        shop_inventory (List[Item]): Items available for trade.
    """
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = "Merchant"
    pos: Tuple[int, int] = (0, 0)
    icon: str = "🧙‍♂️"
    dialog: List[str] = field(default_factory=list)
    shop_inventory: List[Item] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        """Custom serialization to handle nested Item objects."""
        d = vars(self).copy()
        d["shop_inventory"] = [vars(i) for i in self.shop_inventory]
        return d

@dataclass
class Character:
    """
    Represents a player-controlled party member.
    
    This class bridges the gap between hard RPG stats (HP, Str) and 
    narrative identity (Personality, Backstory).
    """
    # Core Identity
    name: str = "Unknown"
    char_class: str = "Commoner"
    
    # Narrative Attributes (Used by Soft Engine)
    portrait: str = "default.png"
    age: int = 25
    sex: str = "Unknown"
    alignment: str = "Neutral"
    appearance: str = "A mysterious figure."
    backstory: str = "No history recorded."
    lineage: str = "Unknown"
    
    # AI Personality Model (Used by AgentScope)
    personality: List[str] = field(default_factory=list)
    likes: List[str] = field(default_factory=list)
    dislikes: List[str] = field(default_factory=list)
    
    # Survival Stats (Managed by Hard Engine)
    hp: int = 100
    max_hp: int = 100
    mana: int = 50
    max_mana: int = 50
    food: int = 100 # Hunger (0 = Starving)
    drink: int = 100 # Thirst (0 = Dehydrated)
    luck: int = 10
    
    # Combat Attributes
    strength: int = 10
    melee: int = 10
    range_stat: int = 10
    magic: int = 10
    
    # Equipment & Status
    status_effects: List[str] = field(default_factory=list)
    inventory: List[Item] = field(default_factory=list) # Personal inventory (deprecated in favor of shared?)
    equipment: Dict[str, Optional[Item]] = field(default_factory=lambda: {"main_hand": None, "armor": None})

    def to_dict(self) -> Dict[str, Any]:
        """Serialize the character for API/Storage."""
        return {
            "name": self.name,
            "class": self.char_class,
            "identity": {
                "age": self.age, "sex": self.sex, "alignment": self.alignment,
                "appearance": self.appearance, "backstory": self.backstory,
                "lineage": self.lineage, "personality": self.personality,
                "likes": self.likes, "dislikes": self.dislikes
            },
            "portrait": self.portrait,
            "stats": {
                "hp": self.hp, "max_hp": self.max_hp,
                "mana": self.mana, "max_mana": self.max_mana,
                "food": self.food, "drink": self.drink,
                "luck": self.luck,
                "strength": self.strength,
                "melee": self.melee,
                "range": self.range_stat,
                "magic": self.magic
            },
            "status": self.status_effects,
            "inventory": [vars(i) for i in self.inventory],
            "equipment": {k: (vars(v) if v else None) for k, v in self.equipment.items()}
        }

# ==========================================
# Section 1: Game State Container
# ==========================================

class GameState:
    """
    Holds the mutable state of a single game session.
    All transient game data lives here.
    """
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
            "map_size": self.map_size
        }
        
    def save_to_file(self, filename="autosave.json"):
        """Persist state to disk."""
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
            stats = p_data["stats"]
            c.hp = stats["hp"]
            c.max_hp = stats["max_hp"]
            c.mana = stats["mana"]
            c.max_mana = stats["max_mana"]
            c.strength = stats["strength"]
            c.melee = stats["melee"]
            c.range_stat = stats["range"]
            c.magic = stats.get("magic", 10)
            c.luck = stats.get("luck", 10)
            
            self.party.append(c)
            
        return True

# ==========================================
# Section 2: Procedural Generation Logic
# ==========================================

class WorldGenerator:
    """
    Handles the creation of the game world.
    Generates walls, items, exits, and enemy spawns based on level difficulty.
    """
    def __init__(self, size: Tuple[int, int] = (10, 10)):
        self.size = size
        
    def generate_level(self, level: int = 1) -> Tuple[Set[Tuple[int, int]], Set[Tuple[int, int]], Dict[Tuple[int, int], Item], List[Enemy], List[NPC]]:
        """
        Generates a full level layout.
        
        Algorithm:
        1.  Create a box of outer walls.
        2.  Sprinkle random internal walls (density increases with level).
        3.  Place exactly 1 Exit.
        4.  Place items and enemies in valid (empty) spots.
        
        Args:
            level (int): Difficulty level (1-5).
            
        Returns:
            Tuple containing walls, exits, items, enemies, and NPCs.
        """
        walls = set()
        exits = set()
        items = {}
        enemies = []
        npcs = []
        
        # 1. Outer Walls (The Box)
        for x in range(self.size[0]):
            walls.add((x, -1))
            walls.add((x, self.size[1]))
        for y in range(self.size[1]):
            walls.add((-1, y))
            walls.add((self.size[0], y))

        # 2. Random Obstacles (Density increases with level)
        area = self.size[0] * self.size[1]
        density = 0.2 + (level * 0.02)
        num_walls = int(area * density)
        
        while len(walls) < num_walls:
            pos = self._random_pos()
            if pos != (0, 0): walls.add(pos)
            
        # 3. Exits (Doors) - Always 1 per level
        while len(exits) < 1:
            pos = self._random_pos()
            if pos != (0, 0) and pos not in walls:
                exits.add(pos)
                
        # 4. Win Item (Golden Scarab) at Level 5
        if level == 5:
            scarab_pos = self._random_pos()
            while scarab_pos in walls or scarab_pos == (0,0) or scarab_pos in exits:
                 scarab_pos = self._random_pos()
            items[scarab_pos] = Item("Golden Scarab", "Artifact", "The key to eternal life (and winning).", "🪲", {"value": 1000})

        # 5. Items (Loot)
        if level != 5:
            loot_table = [
                Item("Health Potion", "Consumable", "Restores HP", "🧪", {"hp": 20}),
                Item("Mana Crystal", "Consumable", "Restores Mana", "💎", {"mana": 20}),
                Item("Ancient Coin", "Valuable", "Old currency", "🪙", {"value": 10}),
                Item("Scarab Amulet", "Armor", "Protects against curse", "🧿", {"luck": 5}),
                Item("Khopesh", "Weapon", "Curved blade", "🗡️", {"melee": 5})
            ]
            
            for _ in range(3 + level):
                pos = self._random_pos()
                if pos != (0, 0) and pos not in walls and pos not in exits and pos not in items:
                    items[pos] = random.choice(loot_table)
        
        # 6. Enemies (Scale with Level)
        num_enemies = 1 + (level // 2)
        for _ in range(num_enemies):
            epos = self._random_pos()
            while epos in walls or epos == (0,0) or epos in exits:
                epos = self._random_pos()
            
            hp = 30 + (level * 10)
            name = f"Mummy Lvl {level}"
            if level == 5:
                name = "Pharaohs Guardian"
                hp = 100
                
            enemies.append(Enemy(pos=epos, name=name, hp=hp))
            
        # 7. NPCs (Only on lower levels)
        if level <= 3 and random.random() > 0.6:
            npos = self._random_pos()
            while npos in walls or npos == (0,0):
                npos = self._random_pos()
            
            merchant = NPC(pos=npos, name="Wandering Trader", icon="🧙‍♂️")
            merchant.dialog = ["Welcome, traveler.", "Only dust remains here.", "Trade?"]
            merchant.shop_inventory = [
                Item("Torch", "Tool", "Lights the way", "🔥", {"light": 10}),
                Item("Rope", "Tool", "For climbing", "➰", {"utility": 5}),
                Item("Obsidian Dagger", "Weapon", "Sharp", "🗡️", {"melee": 8})
            ]
            npcs.append(merchant)
            
        return walls, exits, items, enemies, npcs

    def _random_pos(self) -> Tuple[int, int]:
        return (random.randint(0, self.size[0]-1), random.randint(0, self.size[1]-1))

# ==========================================
# Section 3: Main Game Controller
# ==========================================

class ScarabOfRaGame:
    """
    The Facade Controller for the game system.
    
    This class exposes the public API for the frontend/API layer.
    It orchestrates the interaction between the "Hard" engine logic (State, Generator)
    and the "Soft" narrative logic (Agents, Council).
    """
    def __init__(self, director_agent=None):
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
        self.council = NarrativeCouncil(self.state, director_agent)
        
    def _update_survival_stats(self) -> str:
        """
        Apply periodic survival ticks (Hunger/Thirst).
        
        Returns:
            str: Narrative description of any suffering (e.g., "X is starving").
        """
        narrative = ""
        for char in self.state.party:
            # Decay (slowly) - every 5 turns
            if self.state.turn_count % 5 == 0: 
                char.food = max(0, char.food - 1)
                char.drink = max(0, char.drink - 1)
            
            # Damage from starvation/dehydration
            if char.food == 0 or char.drink == 0:
                damage = 2
                char.hp = max(0, char.hp - damage)
                if char.hp <= 0:
                     narrative += f" {char.name} collapses from exhaustion!"
                     # TODO: Handle death (remove from party or game over)
                elif self.state.turn_count % 10 == 0:
                     narrative += f" {char.name} is starving!"
        return narrative

    def move(self, direction: str) -> str:
        """
        Attempt to move the player in a cardinal direction.
        
        Args:
            direction (str): "north", "south", "east", "west".
            
        Returns:
            str: Narrative result of the move action.
        """
        dx, dy = 0, 0
        if direction == "north": dy = -1
        elif direction == "south": dy = 1
        elif direction == "east": dx = 1
        elif direction == "west": dx = -1
        else: return "Invalid direction"
        
        # Calculate proposed new position
        new_x = self.state.player_pos[0] + dx
        new_y = self.state.player_pos[1] + dy
        new_pos = (new_x, new_y)
        
        # 1. Boundary Check
        if not (0 <= new_x < self.state.map_size[0] and 0 <= new_y < self.state.map_size[1]):
            return "You bump into the edge of the world."
            
        # 2. Collision Check (Walls)
        if new_pos in self.state.walls:
            return "You bump into a wall."

        # 3. NPC Interaction (Block move, open dialog)
        for npc in self.state.npcs:
            if npc.pos == new_pos:
                return f"NPC_INTERACT:{npc.name}" # Frontend should handle this signal
                
        # 4. Enemy Interaction (Combat/Block)
        for enemy in self.state.enemies:
            if enemy.pos == new_pos:
                return f"The {enemy.name} blocks your path! Hissing..."

        # 5. Apply Move
        self.state.player_pos = new_pos
        self.state.turn_count += 1
        
        narrative_extras = ""

        # 6. Exit Check (Win/Next Level)
        if new_pos in self.state.exits:
            # Check for Win Condition (Golden Scarab)
            has_scarab = False
            for item in self.state.inventory:
                if item and item.name == "Golden Scarab":
                    has_scarab = True
                    break
            
            if has_scarab:
                return "VICTORY! You have escaped with the Golden Scarab of Ra!"
            
            # Generate new level
            self.state.level += 1
            w, e, i, en, np = self.generator.generate_level(self.state.level)
            self.state.walls = w
            self.state.exits = e
            self.state.ground_items = i
            self.state.enemies = en
            self.state.npcs = np
            self.state.player_pos = (0, 0) # Reset pos (or keep safe)
            narrative_extras = f" You descend deeper into the tomb. (Level {self.state.level})"
        
        # 7. Item Pickup Check
        if new_pos in self.state.ground_items:
            item = self.state.ground_items.pop(new_pos)
            # Find empty slot
            picked = False
            for idx in range(len(self.state.inventory)):
                if self.state.inventory[idx] is None:
                    self.state.inventory[idx] = item
                    narrative_extras += f" You picked up {item.name}."
                    picked = True
                    break
            if not picked:
                narrative_extras += f" You found {item.name}, but your inventory is full."
                self.state.ground_items[new_pos] = item # Put it back

        # 8. Generate Narrative via Council
        # Context: Who is leading? Just picking first member for now.
        leader = self.state.party[0] if self.state.party else None
        context = {
            "character": leader,
            "direction": direction,
            "pos": self.state.player_pos
        }
        narrative = self.council.deliberate("move", context)
        narrative += narrative_extras
        
        self.state.history.append(f"GM: {narrative}")
        
        # 9. Process Enemy Turns (AI)
        self._process_enemies()
        
        # 10. Survival Stats
        survival_msg = self._update_survival_stats()
        if survival_msg:
            narrative += survival_msg
            self.state.history.append(f"SYSTEM: {survival_msg}")

        return narrative

    def _process_enemies(self):
        """
        Execute AI for all enemies.
        Logic: Stalk player -> Move closer -> Attack if adjacent.
        """
        player_pos = self.state.player_pos
        px, py = player_pos
        
        # Safe Zone Check (Top-left 3x3 is safe for spawn landing)
        if px < 3 and py < 3: 
            return

        for enemy in self.state.enemies:
            ex, ey = enemy.pos
            
            # Determine direction (Manhattan)
            dx = 0
            dy = 0
            
            if abs(px - ex) > abs(py - ey):
                dx = 1 if px > ex else -1
            else:
                dy = 1 if py > ey else -1
            
            new_pos = (ex + dx, ey + dy)
            
            # Wall Collision Check
            if new_pos not in self.state.walls:
                enemy.pos = new_pos
                
            # Attack / Collision Check
            # If enemy is adjacent or on top
            if abs(px - enemy.pos[0]) <= 1 and abs(py - enemy.pos[1]) <= 1:
                self.state.history.append(f"COMBAT: The {enemy.name} grabs you!")
                self.state.player_pos = (0, 0) # Kickback
                self.state.history.append(f"SYSTEM: You are dragged back to the entrance.")
                break # Stop processing other enemies since player moved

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
        
        # Spellcasting
        if action.startswith("cast "):
            spell = action.replace("cast ", "").strip()
            # Narrative Council for spell effects!
            narrative = self.council.deliberate("cast", {"spell": spell, "character": self.state.party[0]})
            self.state.history.append(f"GM: {narrative}")
            return narrative
            
        # Fallback
        return "Unknown action."

    def update_character(self, name: str, data: Dict[str, Any]) -> str:
        """
        Updates a character"s RPG data.
        Often used by the "Writer"s Room" agent to inject generated backstory.
        """
        target = None
        for c in self.state.party:
            if c.name == name:
                target = c
                break
        
        if not target:
            return f"Character {name} not found."
            
        # Update fields if provided
        if "age" in data and data["age"] is not None: target.age = int(data["age"])
        if "sex" in data and data["sex"] is not None: target.sex = data["sex"]
        if "alignment" in data and data["alignment"] is not None: target.alignment = data["alignment"]
        if "appearance" in data and data["appearance"] is not None: target.appearance = data["appearance"]
        if "backstory" in data and data["backstory"] is not None: target.backstory = data["backstory"]
        if "personality" in data and data["personality"] is not None: 
            if isinstance(data["personality"], str):
                target.personality = [x.strip() for x in data["personality"].split(",")]
            elif isinstance(data["personality"], list):
                target.personality = data["personality"]
            
        return f"Updated records for {name}."
    
    def recruit_member(self, name: str, char_class: str) -> str:
        """
        Adds a new member to the party.
        """
        if len(self.state.party) >= 4:
            return "Party is full (4/4)."
            
        c = None
        # Basic stats based on class
        if char_class.lower() == "fighter":
            c = Character(name=name, char_class="Fighter", portrait="fighter.png", strength=14, hp=120, max_hp=120)
        elif char_class.lower() == "rogue":
            c = Character(name=name, char_class="Rogue", portrait="rogue.png", strength=10, melee=12, range_stat=12)
        elif char_class.lower() == "mage":
            c = Character(name=name, char_class="Mage", portrait="mage.png", strength=6, mana=100, max_mana=100)
        else:
            c = Character(name=name, char_class="Unknown", portrait="default.png")
            
        self.state.party.append(c)
        
        # Narrative Council deliberation
        context = {"character": c}
        narrative = self.council.deliberate("recruit", context)
        
        # We return the narrative so the API can log it
        return narrative

    def swap_inventory(self, from_slot: int, to_slot: int):
        """
        Moves items within the shared inventory list.
        """
        inv = self.state.inventory
        if 0 <= from_slot < len(inv) and 0 <= to_slot < len(inv):
            inv[from_slot], inv[to_slot] = inv[to_slot], inv[from_slot]

