"""
Echo System
===========
Persistent multi-session memory for the Scarab of Ra.

When a player character dies, their death is recorded as a "LoreEntry"
tagged ``player_echo`` in the RAG database. A 💀 corpse item is placed
at the death position in ``ground_items`` so future players can loot it.

When a player moves into a new room, ``_check_echoes`` queries the lore
DB and surfaces a brief ghost message into the history log.

Mixin contract — the host class must provide:
    self.state  — a GameState instance
"""

from typing import Tuple


class EchoSystem:
    """
    Mixin that records and surfaces player-death echoes.

    Requires the host class to have:
        self.state  — a GameState instance
    """

    def _record_echo(
        self,
        character,
        cause: str,
        pos: Tuple[int, int] = None,
    ):
        """
        Record a player's death as a persistent Echo in the lore database.
        Also places a 💀 corpse Item at the death position for future players.

        Args:
            character: The Character that died.
            cause:     Short cause-of-death string (e.g. "mummy", "starvation").
            pos:       Grid position of death. Defaults to current player position.
        """
        if pos is None:
            pos = self.state.player_pos
        px, py = pos

        # Pick the best item to "leave behind" as a lore flavour detail
        loot = "their trusty pack"
        for item in self.state.inventory:
            if item is not None:
                loot = item.name
                break

        echo_content = (
            f"The skeletal remains of {character.name} the {character.char_class} "
            f"lie at map coordinates [({px}, {py})], Level {self.state.level}. "
            f"They were slain by {cause}. "
            f"Their corpse still clutches {loot}. A grim warning to those who follow."
        )

        # ---- Write to persistent RAG lore ----
        try:
            import uuid
            from framework.lore import LORE_MANAGER, LoreEntry
            entry = LoreEntry(
                id=str(uuid.uuid4()),
                title=f"Echo of {character.name}",
                content=echo_content,
                tags=["player_echo", "corpse", f"level_{self.state.level}"],
                author_id="mummy's curse",
            )
            LORE_MANAGER.add_entry(entry)
            self.state.history.append("SYSTEM: Your Echo has been recorded to the timeline.")
        except Exception as e:
            print(f"[Echo] Failed to record lore entry: {e}")

        # ---- Place corpse item in ground_items for future players ----
        try:
            from game.entities import Item as EchoItem
            corpse = EchoItem(
                name=f"Remains of {character.name}",
                type="Echo",
                description=echo_content,
                icon="💀",
                stats={"loot": loot, "luck": 1},
            )
            # Avoid overwriting existing items — try adjacent tiles
            drop_pos = pos
            if drop_pos in self.state.ground_items:
                for dx, dy in [(0, 1), (1, 0), (0, -1), (-1, 0)]:
                    candidate = (px + dx, py + dy)
                    if (
                        candidate not in self.state.walls
                        and candidate not in self.state.ground_items
                    ):
                        drop_pos = candidate
                        break
            self.state.ground_items[drop_pos] = corpse
        except Exception as e:
            print(f"[Echo] Failed to place corpse item: {e}")

    def _check_echoes(self, pos: Tuple[int, int]):
        """
        Query the lore database for player echoes near the given position.
        Surfaces one ghost message per step into the history log.

        Silently ignored if the lore query fails — never crashes the game.
        """
        try:
            from framework.lore import LORE_MANAGER
            px, py = pos
            results = LORE_MANAGER.retrieve(
                f"skeletal remains level {self.state.level} ({px}, {py})",
                top_k=1,
            )
            for entry in results:
                if "player_echo" in getattr(entry, "tags", []):
                    snippet = entry.content.split(".")[0] + "."
                    self.state.history.append(f"ECHO: {snippet}")
                    break
        except Exception:
            pass
