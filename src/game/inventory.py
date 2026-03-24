"""
Inventory System
================
All item management logic for the Scarab of Ra.

Handles:
  - Pickup from ground
  - Drop to ground (with adjacent-tile collision avoidance)
  - Swap within inventory grid
  - Equip item from inventory to a character's equipment slot

Mixin contract — the host class must provide:
    self.state  — a GameState instance
"""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    pass


class InventorySystem:
    """
    Mixin providing inventory and equipment management.

    Requires the host class to have:
        self.state  — a GameState instance
    """

    def pickup_item(self) -> str:
        """
        Pick up the item at the player's current tile (if any).

        Returns:
            str: Narrative result message.
        """
        from game.events import GLOBAL_EVENT_BUS, GameEvent

        pos = self.state.player_pos
        if pos not in self.state.ground_items:
            return "Nothing here."

        item = self.state.ground_items[pos]

        # Find first empty inventory slot
        for i in range(len(self.state.inventory)):
            if self.state.inventory[i] is None:
                self.state.inventory[i] = item
                del self.state.ground_items[pos]
                GLOBAL_EVENT_BUS.publish(
                    GameEvent("ItemPickedUp", {"item": item.name}, self.state.level)
                )
                self.state.history.append(f"System: Picked up {item.name}.")
                return f"Picked up {item.name}."

        return "Inventory full."

    def drop_item(self, slot_index: int):
        """
        Drop an item from the shared inventory onto the ground.

        Finds a non-occupied adjacent tile if the current position is taken.
        """
        from game.events import GLOBAL_EVENT_BUS, GameEvent

        inv = self.state.inventory
        if not (0 <= slot_index < len(inv)) or inv[slot_index] is None:
            return

        item = inv[slot_index]
        pos = self.state.player_pos
        px, py = pos

        # Find a valid drop position (current tile or adjacent)
        drop_pos = pos
        if drop_pos in self.state.ground_items:
            for dx, dy in [(0, 1), (1, 0), (0, -1), (-1, 0), (1, 1), (-1, -1), (-1, 1), (1, -1)]:
                candidate = (px + dx, py + dy)
                if candidate not in self.state.walls and candidate not in self.state.ground_items:
                    drop_pos = candidate
                    break

        self.state.ground_items[drop_pos] = item
        inv[slot_index] = None
        GLOBAL_EVENT_BUS.publish(
            GameEvent("ItemDropped", {"item": item.name}, self.state.level)
        )
        self.state.history.append(f"System: Dropped {item.name}.")

    def swap_inventory(self, from_slot: int, to_slot: int):
        """
        Swap two items within the shared inventory grid.
        """
        inv = self.state.inventory
        if 0 <= from_slot < len(inv) and 0 <= to_slot < len(inv):
            inv[from_slot], inv[to_slot] = inv[to_slot], inv[from_slot]

    def equip_item(self, char_name: str, slot_index: int, equip_slot: str) -> str:
        """
        Equip an item from the shared inventory to a character's equipment slot.
        If the equipment slot is occupied, the items are swapped.

        Args:
            char_name:   Name of the character equipping the item.
            slot_index:  Index in the shared inventory.
            equip_slot:  Equipment slot key (e.g. "main_hand", "body").

        Returns:
            str: Result message.
        """
        target = next(
            (c for c in self.state.party if c.name == char_name), None
        )
        if not target:
            return "Character not found."

        inv = self.state.inventory
        if not (0 <= slot_index < len(inv)):
            return "Invalid slot."
        if equip_slot not in target.equipment:
            return "Invalid equipment slot."
        if inv[slot_index] is None:
            return "No item in that slot."

        item_to_equip = inv[slot_index]
        current_equipped = target.equipment[equip_slot]

        # Swap: inventory gets old equipped item, character gets new one
        target.equipment[equip_slot] = item_to_equip
        inv[slot_index] = current_equipped

        self.state.history.append(
            f"System: {target.name} equipped {item_to_equip.name} in {equip_slot}."
        )
        return f"{target.name} equipped {item_to_equip.name}."
