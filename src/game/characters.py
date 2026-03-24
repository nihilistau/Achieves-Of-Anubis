"""
Character System
================
Party management for the Scarab of Ra.

Handles:
  - Updating existing character identity data (backstory, appearance, etc.)
  - Recruiting new party members with class-based starting stats

Mixin contract — the host class must provide:
    self.state   — a GameState instance
    self.council — a ScarabCouncil instance (for recruit narration)
"""

from typing import Any, Dict


class CharacterSystem:
    """
    Mixin providing party and character management.

    Requires the host class to have:
        self.state   — a GameState instance
        self.council — a ScarabCouncil instance
    """

    def update_character(self, name: str, data: Dict[str, Any]) -> str:
        """
        Update a character's RPG identity data.

        Often called by the Writers' Room agent to inject AI-generated
        backstory, personality traits, and appearance descriptions.

        Args:
            name: Character name to update.
            data: Dict of fields to update (age, sex, alignment, appearance,
                  backstory, personality).

        Returns:
            str: Confirmation or error message.
        """
        target = next((c for c in self.state.party if c.name == name), None)
        if not target:
            return f"Character {name} not found."

        if "age" in data and data["age"] is not None:
            target.age = int(data["age"])
        if "sex" in data and data["sex"] is not None:
            target.sex = data["sex"]
        if "alignment" in data and data["alignment"] is not None:
            target.alignment = data["alignment"]
        if "appearance" in data and data["appearance"] is not None:
            target.appearance = data["appearance"]
        if "backstory" in data and data["backstory"] is not None:
            target.backstory = data["backstory"]
        if "personality" in data and data["personality"] is not None:
            if isinstance(data["personality"], str):
                target.personality = [x.strip() for x in data["personality"].split(",")]
            elif isinstance(data["personality"], list):
                target.personality = data["personality"]

        return f"Updated records for {name}."

    def recruit_member(self, name: str, char_class: str) -> str:
        """
        Add a new character to the party (max 4).

        Assigns class-appropriate starting stats, then asks the Narrative
        Council for a recruitment description.

        Args:
            name:       The new character's name.
            char_class: "fighter", "rogue", or "mage" (case-insensitive).

        Returns:
            str: Narrative result from the Council.
        """
        from game.entities import Character

        if len(self.state.party) >= 4:
            return "Party is full (4/4)."

        cls = char_class.lower()
        if cls == "fighter":
            c = Character(
                name=name, char_class="Fighter", portrait="fighter.png",
                strength=14, hp=120, max_hp=120,
            )
        elif cls == "rogue":
            c = Character(
                name=name, char_class="Rogue", portrait="rogue.png",
                strength=10, melee=12, range_stat=12,
            )
        elif cls == "mage":
            c = Character(
                name=name, char_class="Mage", portrait="mage.png",
                strength=6, mana=100, max_mana=100,
            )
        else:
            c = Character(name=name, char_class="Unknown", portrait="default.png")

        self.state.party.append(c)

        # Ask the Council to narrate the recruitment
        narrative = self.council.deliberate("recruit", {"character": c})
        return narrative
