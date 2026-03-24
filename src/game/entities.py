from typing import List, Dict, Any, Tuple, Optional
import uuid
from dataclasses import dataclass, field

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
        is_invincible (bool): If True, cannot be killed.
        spawn_turn (int): The turn number when this enemy becomes active.
        damage (int): Base damage dealt to player.
    """
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = "Mummy"
    pos: Tuple[int, int] = (0, 0)
    icon: str = "🧟"
    state: str = "idle"
    hp: int = 50
    is_invincible: bool = False
    spawn_turn: int = 0
    damage: int = 10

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
    equipment: Dict[str, Optional[Item]] = field(default_factory=lambda: {
        "head": None, 
        "body": None, 
        "main_hand": None, 
        "off_hand": None, 
        "accessory": None
    })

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
