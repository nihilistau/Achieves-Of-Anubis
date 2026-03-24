from typing import Tuple, Set, Dict, List
import random
from .entities import Item, Enemy, NPC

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

        # 2. Internal walls (level-themed generation)
        self._generate_level_walls(level, walls)
            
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

        # 5. Items (Level-themed loot)
        if level != 5:
            loot_table = self._get_loot_table(level)
            for _ in range(3 + level):
                pos = self._random_pos()
                while pos in walls or pos == (0, 0) or pos in exits or pos in items:
                    pos = self._random_pos()
                items[pos] = random.choice(loot_table)
                
        # 5b. The Echo System (Persistent Player Remains)
        try:
            from framework.lore import LORE_MANAGER
            # Query the RAG system for dead players on this specific depth
            echoes = LORE_MANAGER.retrieve(f"Echo of player level {level}", limit=2)
            for echo in echoes:
                if "corpse" in echo.tags and f"level_{level}" in echo.tags:
                    pos = self._random_pos()
                    while pos in walls or pos == (0, 0) or pos in exits or pos in items:
                        pos = self._random_pos()
                        
                    # Parse the dropped item name from the lore text if possible, else random
                    loot_name = "Dusty Pack"
                    if "clutches " in echo.content:
                         loot_block = echo.content.split("clutches ")[1]
                         loot_name = loot_block.split(".")[0].strip()
                         
                    items[pos] = Item(
                        name=f"Remains: {echo.title.replace('Echo of ', '')}",
                        type="Echo",
                        description=echo.content,
                        icon="☠️",
                        stats={"loot": loot_name}
                    )
        except Exception as e:
            print(f"Echo System Generation Error: {e}")
        
        # 6. Enemies (Level-themed archetypes)

        # The Mummy — always present, dormant until curse phase 2
        mummy_pos = self._random_pos()
        while mummy_pos in walls or mummy_pos == (0, 0) or mummy_pos in exits:
            mummy_pos = self._random_pos()
        mummy = Enemy(pos=mummy_pos, name="The Mummy", icon="🧟", hp=999, is_invincible=True, damage=100)
        mummy.spawn_turn = 16  # Activates at Curse Phase 2
        enemies.append(mummy)

        # Level-themed enemy spawns
        spawn_table = self._get_enemy_spawn_table(level)
        for enemy_def in spawn_table:
            epos = self._random_pos()
            while epos in walls or epos == (0, 0) or epos in exits:
                epos = self._random_pos()
            enemies.append(Enemy(
                pos=epos,
                name=enemy_def["name"],
                icon=enemy_def["icon"],
                hp=enemy_def["hp"],
                damage=enemy_def["damage"],
                spawn_turn=enemy_def.get("spawn_turn", 0),
            ))
            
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

    def _generate_level_walls(self, level: int, walls: set):
        """Generate internal walls with level-appropriate density and pattern."""
        w, h = self.size

        if level == 1:
            # Antechamber: sparse, open — 10% density
            count = int(w * h * 0.10)
            for _ in range(count):
                pos = self._random_pos()
                if pos != (0, 0):
                    walls.add(pos)

        elif level == 2:
            # Hall of Records: long corridors (horizontal walls with gaps)
            for y in range(2, h - 1, 3):
                gap = random.randint(1, w - 2)
                for x in range(w):
                    if x != gap and (x, y) != (0, 0):
                        walls.add((x, y))

        elif level == 3:
            # Lower Sanctum: dense maze — 30% density
            count = int(w * h * 0.30)
            for _ in range(count):
                pos = self._random_pos()
                if pos != (0, 0):
                    walls.add(pos)

        elif level == 4:
            # Ceremonial Chamber: symmetric layout around center
            cx, cy = w // 2, h // 2
            count = int(w * h * 0.15)
            for _ in range(count):
                x = random.randint(0, cx)
                y = random.randint(0, cy)
                if (x, y) != (0, 0):
                    walls.add((x, y))
                    # Mirror across both axes
                    walls.add((w - 1 - x, y))
                    walls.add((x, h - 1 - y))
                    walls.add((w - 1 - x, h - 1 - y))

        elif level >= 5:
            # The Depths: minimal walls, open cavern with central plinth
            cx, cy = w // 2, h // 2
            # Ring of stones around center
            for dx in range(-2, 3):
                for dy in range(-2, 3):
                    if abs(dx) == 2 or abs(dy) == 2:
                        pos = (cx + dx, cy + dy)
                        if 0 <= pos[0] < w and 0 <= pos[1] < h and pos != (0, 0):
                            walls.add(pos)

        else:
            # Fallback: random scatter
            count = int(w * h * 0.20)
            for _ in range(count):
                pos = self._random_pos()
                if pos != (0, 0):
                    walls.add(pos)

    def _get_loot_table(self, level: int) -> List[Item]:
        """Return level-appropriate loot items."""
        # Common items available on all levels
        common = [
            Item("Health Potion", "Consumable", "A clay vial of bitter restorative", "🧪", {"hp": 20}),
            Item("Mana Crystal", "Consumable", "Quartz suffused with residual prayer-energy", "💎", {"mana": 20}),
        ]

        if level == 1:
            return common + [
                Item("Oil Flask", "Consumable", "Fuel for the lantern. Precious.", "🛢️", {"oil": 15}),
                Item("Torch", "Tool", "Lights a 3-tile radius for 10 turns", "🔥", {"light": 10}),
                Item("Dry Rations", "Consumable", "Hard bread and dried meat", "🍞", {"food": 15}),
                Item("Chalk", "Tool", "For marking passages already explored", "🖍️", {"utility": 1}),
                Item("Waterskin", "Consumable", "Tepid but drinkable", "💧", {"drink": 15}),
            ]
        elif level == 2:
            return common + [
                Item("Papyrus Fragment", "Lore", "Scribe's notes — faded but legible", "📜", {"lore": 1}),
                Item("Antidote", "Consumable", "Herbal tincture. Neutralizes cobra venom.", "🧴", {"cure_poison": 1}),
                Item("Ink Pot", "Tool", "For transcribing inscriptions", "🖋️", {"utility": 2}),
                Item("Ancient Coin", "Valuable", "Electrum. Still holds value.", "🪙", {"value": 15}),
                Item("Oil Flask", "Consumable", "Fuel for the lantern. Precious.", "🛢️", {"oil": 15}),
            ]
        elif level == 3:
            return common + [
                Item("Obsidian Blade", "Weapon", "Volcanic glass, sharper than steel", "🗡️", {"melee": 8}),
                Item("Electrum Ring", "Accessory", "Faint warmth emanates from within", "💍", {"luck": 3, "magic": 2}),
                Item("Blessed Amulet", "Armor", "Inscribed with prayers to Thoth", "🧿", {"luck": 5}),
                Item("Antidote", "Consumable", "Herbal tincture. Neutralizes venom.", "🧴", {"cure_poison": 1}),
            ]
        elif level == 4:
            return common + [
                Item("Crystal Phial", "Consumable", "Concentrated essence of restoration", "⚗️", {"hp": 40}),
                Item("Ankh of Warding", "Accessory", "Repels undead in a small radius", "☥", {"protection": 10}),
                Item("Khopesh", "Weapon", "Curved bronze blade of the guard-priests", "⚔️", {"melee": 10}),
            ]
        else:
            return common

    def _get_enemy_spawn_table(self, level: int) -> List[Dict]:
        """Return a list of enemy definitions appropriate for the given level."""
        spawns = []

        if level == 1:
            # Antechamber: Cobras as stationary sentinels, maybe a monkey
            spawns.append({"name": "Cobra Sentinel", "icon": "🐍", "hp": 15, "damage": 8})
            if random.random() < 0.45:
                spawns.append({"name": "Temple Monkey", "icon": "🐒", "hp": 20, "damage": 5})

        elif level == 2:
            # Hall of Records: Cobras + Scorpion swarms
            spawns.append({"name": "Cobra Sentinel", "icon": "🐍", "hp": 20, "damage": 10})
            for _ in range(random.randint(2, 3)):
                spawns.append({"name": "Tomb Scorpion", "icon": "🦂", "hp": 12, "damage": 6})

        elif level == 3:
            # Lower Sanctum: Shadows emerge, scorpions persist
            spawns.append({"name": "Shadow", "icon": "👤", "hp": 40, "damage": 12, "spawn_turn": 0})
            spawns.append({"name": "Cobra Sentinel", "icon": "🐍", "hp": 25, "damage": 12})
            for _ in range(2):
                spawns.append({"name": "Tomb Scorpion", "icon": "🦂", "hp": 15, "damage": 8})

        elif level == 4:
            # Ceremonial Chamber: Shadows dominate, Hollow Ones appear
            for _ in range(2):
                spawns.append({"name": "Shadow", "icon": "👤", "hp": 50, "damage": 15, "spawn_turn": 0})
            spawns.append({"name": "Hollow One", "icon": "💀", "hp": 60, "damage": 20})

        elif level >= 5:
            # The Depths: minimal enemies, the space itself is the threat
            spawns.append({"name": "Shadow", "icon": "👤", "hp": 60, "damage": 18, "spawn_turn": 0})

        return spawns

    def _random_pos(self) -> Tuple[int, int]:
        return (random.randint(0, self.size[0]-1), random.randint(0, self.size[1]-1))
