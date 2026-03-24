"""
Movement System
===============
All player movement and world-transition logic for the Scarab of Ra.

Handles:
  - Cardinal direction movement (N/S/E/W) with boundary/wall/NPC/enemy checks
  - Exit detection: win condition (Golden Scarab) or level transition
  - Echo corpse auto-looting on tile entry
  - Coordinating the turn loop: Council narration → Echo surfacing →
    Enemy AI → Survival tick

Mixin contract — the host class must provide:
    self.state     — a GameState instance
    self.generator — a WorldGenerator instance
    self.council   — a ScarabCouncil instance
    self._check_echoes(pos)                           — from EchoSystem
    self._process_enemies()                           — from CombatSystem
    self._update_survival_stats() -> str              — from CombatSystem
"""

from typing import Tuple


class MovementSystem:
    """
    Mixin providing cardinal movement and the per-turn game loop.

    Requires the host class to also inherit from (or provide methods of):
        EchoSystem    — _check_echoes
        CombatSystem  — _process_enemies, _update_survival_stats
    """

    # Directional vector table
    _DIRECTION_MAP = {
        "north": (0, -1),
        "south": (0, 1),
        "east":  (1, 0),
        "west":  (-1, 0),
    }

    def move(self, direction: str) -> str:
        """
        Attempt to move the player one step in a cardinal direction.

        Full turn sequence on a successful move:
          1.  Boundary check
          2.  Wall collision check
          3.  NPC block (returns interaction signal)
          4.  Enemy block (returns flavour string)
          5.  Apply move + increment turn counter
          6.  Exit / level-transition check
          7.  Auto-pickup (with Echo corpse loot handling)
          8.  Council narrative
          9.  Surface Echo ghosts for this tile
          10. Enemy AI turns
          11. Survival stat tick

        Args:
            direction: "north", "south", "east", or "west".

        Returns:
            str: Narrative result of the move action.
        """
        delta = self._DIRECTION_MAP.get(direction)
        if delta is None:
            return "Invalid direction"

        # Paralysis check: consume the effect and skip the move
        leader = self.state.party[0] if self.state.party else None
        if leader and "paralyzed" in leader.status_effects:
            leader.status_effects.remove("paralyzed")
            self.state.turn_count += 1
            self.state.history.append(f"SYSTEM: {leader.name} is paralyzed and cannot move!")
            self._process_enemies()
            survival_msg = self._update_survival_stats()
            msg = f"{leader.name} strains against the paralytic venom but cannot move!"
            if survival_msg:
                msg += " " + survival_msg
            return msg

        dx, dy = delta

        new_x = self.state.player_pos[0] + dx
        new_y = self.state.player_pos[1] + dy
        new_pos = (new_x, new_y)

        # 1. Boundary check
        w, h = self.state.map_size
        if not (0 <= new_x < w and 0 <= new_y < h):
            return "You bump into the edge of the world."

        # 2. Wall collision
        if new_pos in self.state.walls:
            return "You bump into a wall."

        # 3. NPC block
        for npc in self.state.npcs:
            if npc.pos == new_pos:
                return f"NPC_INTERACT:{npc.name}"

        # 4. Enemy block
        for enemy in self.state.enemies:
            if enemy.pos == new_pos:
                return f"The {enemy.name} blocks your path! Hissing..."

        # 5. Apply move
        self.state.player_pos = new_pos
        self.state.turn_count += 1
        narrative_extras = ""

        # 6. Exit / level-transition check
        if new_pos in self.state.exits:
            narrative_extras = self._handle_exit(new_pos)
            if narrative_extras.startswith("VICTORY"):
                return narrative_extras

        # 7. Auto-pickup (including Echo corpse looting)
        if new_pos in self.state.ground_items:
            narrative_extras += self._auto_pickup(new_pos)

        # 8. Council narrative (with curse phase + level context)
        leader = self.state.party[0] if self.state.party else None
        curse = self.state.get_curse_phase()
        context = {
            "character": leader,
            "direction": direction,
            "pos": self.state.player_pos,
            "curse_phase": curse["phase"],
            "curse_name": curse["name"],
            "level": self.state.level,
            "level_name": self.state.level_name,
        }
        narrative = self.council.deliberate("move", context)
        narrative += narrative_extras
        self.state.history.append(f"GM: {narrative}")

        # 9. Surface Echo ghosts
        self._check_echoes(self.state.player_pos)

        # 10. Enemy AI turns
        self._process_enemies()

        # 11. Survival stat tick
        survival_msg = self._update_survival_stats()
        if survival_msg:
            narrative += " " + survival_msg
            self.state.history.append(f"SYSTEM: {survival_msg}")

        return narrative

    # ---- Internal helpers ----

    def _handle_exit(self, pos: Tuple[int, int]) -> str:
        """Check win condition; if not met, generate the next dungeon level."""
        # Win: player has the Golden Scarab
        for item in self.state.inventory:
            if item and item.name == "Golden Scarab":
                return "VICTORY! You have escaped with the Golden Scarab of Ra!"

        # Level transition
        self.state.level += 1
        w, e, i, en, np = self.generator.generate_level(self.state.level)
        self.state.walls = w
        self.state.exits = e
        self.state.ground_items = i
        self.state.enemies = en
        self.state.npcs = np
        self.state.player_pos = (0, 0)
        return f" You descend deeper into the tomb. (Level {self.state.level})"

    def _auto_pickup(self, pos: Tuple[int, int]) -> str:
        """
        Auto-pick-up the item at ``pos``.

        For Echo corpses: surface the backstory and convert the corpse
        into lootable gear before trying the inventory.
        """
        from game.entities import Item

        item = self.state.ground_items.pop(pos)
        extras = ""

        # Echo corpse special handling
        if item.type == "Echo":
            extras += f" You approach the skeletal remains. {item.description}"
            loot_name = item.stats.get("loot", "Dusty Pack") if item.stats else "Dusty Pack"
            item = Item(
                name=loot_name,
                type="Loot (Echo)",
                description="Scavenged from a fallen hero.",
                icon="🎒",
                stats={"luck": 1},
            )
            extras += f" You pry {loot_name} from their cold dead hands."

        # Find empty inventory slot
        picked = False
        for idx in range(len(self.state.inventory)):
            if self.state.inventory[idx] is None:
                self.state.inventory[idx] = item
                extras += f" You picked up {item.name}."
                picked = True
                break

        if not picked:
            extras += f" You found {item.name}, but your inventory is full."
            self.state.ground_items[pos] = item  # put it back

        return extras
