"""
Combat System
=============
Extracted combat logic from the ScarabOfRaGame engine.

Handles:
  - Enemy AI movement and attack resolution
  - Survival stat decay (hunger, thirst, poison)
  - Combat damage calculations

This module is imported by `scarab_engine.py` and wired into ScarabOfRaGame
via the CombatSystem mixin. By keeping combat in its own module, we can:
  - Unit-test damage formulas independently of the full engine
  - Swap out combat rulesets without touching movement or map logic
  - Have the RulesCouncil extend this class cleanly

Architecture note:
    ScarabOfRaGame inherits from CombatSystem. All state is shared through
    self.state (a GameState reference), so no data duplication occurs.
"""

from typing import List, Tuple
import random
import logging

logger = logging.getLogger(__name__)


class CombatSystem:
    """
    Mixin providing combat and survival logic to ScarabOfRaGame.

    Requires the host class to have:
        self.state  — a GameState instance
        self._record_echo(character, cause, pos)  — echo recorder
        self._check_echoes(pos)                   — echo surface
    """

    # ------------------------------------------------------------------ #
    # Survival                                                             #
    # ------------------------------------------------------------------ #

    def _update_survival_stats(self) -> str:
        """
        Apply periodic survival ticks (Hunger / Thirst / Poison).

        Called once per turn at the end of move().

        Returns:
            str: Human-readable description of any suffering this tick.
        """
        narrative = ""
        for char in self.state.party:
            # Decay food/drink every 5 turns
            if self.state.turn_count % 5 == 0:
                char.food = max(0, char.food - 1)
                char.drink = max(0, char.drink - 1)

            # Poison tick
            if "poisoned" in char.status_effects:
                char.hp = max(0, char.hp - 1)
                narrative += f" {char.name} is wracked by poison!"
                if char.hp <= 0:
                    narrative += f" {char.name} has died from poison!"
                    self.state.game_over = True
                    self._record_echo(char, cause="poison", pos=self.state.player_pos)

            # Starvation / Dehydration
            if char.food == 0 or char.drink == 0:
                char.hp = max(0, char.hp - 2)
                if char.hp <= 0:
                    narrative += f" {char.name} collapses from exhaustion!"
                    self.state.game_over = True
                    self._record_echo(
                        char,
                        cause="starvation" if char.food == 0 else "dehydration",
                        pos=self.state.player_pos,
                    )
                elif self.state.turn_count % 10 == 0:
                    narrative += f" {char.name} is starving!"

        return narrative.strip()

    # ------------------------------------------------------------------ #
    # Enemy AI + Attack Resolution                                         #
    # ------------------------------------------------------------------ #

    def _process_enemies(self):
        """
        Execute AI for all active enemies: move toward player, then attack.

        Safe zone: the 3×3 top-left corner is protected — enemies won't
        chase there so players aren't immediately overwhelmed on spawn.
        """
        player_pos = self.state.player_pos
        px, py = player_pos

        # Safe zone
        if px < 3 and py < 3:
            return

        for enemy in self.state.enemies:
            if self.state.turn_count < enemy.spawn_turn:
                continue

            self._move_enemy(enemy, player_pos)
            attacked = self._enemy_attack(enemy, player_pos)
            if attacked:
                break  # Only one enemy attacks per turn (original behavior)

    def _move_enemy(self, enemy, player_pos: Tuple[int, int]):
        """Move one enemy one step toward the player (Manhattan pathfinding)."""
        px, py = player_pos
        ex, ey = enemy.pos

        # Choose the dominant axis to move along
        if abs(px - ex) > abs(py - ey):
            dx = 1 if px > ex else -1
            dy = 0
        else:
            dx = 0
            dy = 1 if py > ey else -1

        new_pos = (ex + dx, ey + dy)
        if new_pos not in self.state.walls:
            enemy.pos = new_pos

    def _enemy_attack(self, enemy, player_pos: Tuple[int, int]) -> bool:
        """
        Resolve an enemy attack if it is adjacent to the player.

        Returns True if the enemy was close enough to attack, False otherwise.
        The caller uses this to break the enemy loop (only one attacker per turn).

        Handles:
          - Standard damage
          - Poison chance (25%)
          - Mummy special: teleport player back to origin
          - Player death + Echo recording
        """
        px, py = player_pos
        ex, ey = enemy.pos

        if not (abs(px - ex) <= 1 and abs(py - ey) <= 1):
            return False  # Not adjacent

        self.state.history.append(f"COMBAT: The {enemy.name} attacks!")

        # Apply damage to party leader (shield halves damage)
        target = self.state.party[0]
        actual_damage = enemy.damage
        if "shielded" in target.status_effects:
            actual_damage = actual_damage // 2
            target.status_effects.remove("shielded")
            self.state.history.append("EFFECT: The shield absorbs half the blow!")
        target.hp -= actual_damage
        self.state.history.append(
            f"COMBAT: You take {actual_damage} damage! (HP: {target.hp})"
        )

        # Death
        if target.hp <= 0:
            self.state.history.append("SYSTEM: Leader has fallen!")
            self.state.game_over = True
            self._record_echo(
                target,
                cause=f"combat with {enemy.name}",
                pos=self.state.player_pos,
            )
            return True

        # --- Enemy-specific behaviors ---

        # Cobra: guaranteed venom on hit
        if "Cobra" in enemy.name:
            if "poisoned" not in target.status_effects:
                target.status_effects.append("poisoned")
                self.state.history.append(
                    f"EFFECT: The {enemy.name}'s venom courses through {target.name}'s veins!"
                )
        # Tomb Scorpion: paralytic sting (25% chance to skip next turn)
        elif "Scorpion" in enemy.name:
            if random.random() < 0.4 and "paralyzed" not in target.status_effects:
                target.status_effects.append("paralyzed")
                self.state.history.append(
                    f"EFFECT: {target.name}'s limbs seize — paralytic venom!"
                )
        # Shadow: cold touch (drains mana instead of just HP)
        elif "Shadow" in enemy.name:
            mana_drain = min(target.mana, enemy.damage)
            target.mana = max(0, target.mana - mana_drain)
            self.state.history.append(
                f"EFFECT: The shadow's touch drains {mana_drain} mana from {target.name}!"
            )
        # Mummy special: drag player back to entrance
        elif enemy.name == "The Mummy":
            self.state.player_pos = (0, 0)
            self.state.history.append("SYSTEM: You are dragged back to the entrance.")
        else:
            # Generic enemies: standard poison chance
            if random.random() < 0.25 and "poisoned" not in target.status_effects:
                target.status_effects.append("poisoned")
                self.state.history.append(f"EFFECT: {target.name} has been poisoned!")

        return True

    # ------------------------------------------------------------------ #
    # Spell System                                                         #
    # ------------------------------------------------------------------ #

    # Spell definitions: {name: (mana_cost, description)}
    SPELL_REGISTRY = {
        "fireball": {"mana": 15, "damage": 20, "target": "all_enemies",
                     "desc": "A roaring sphere of flame engulfs the chamber."},
        "heal": {"mana": 10, "hp": 20, "target": "ally",
                 "desc": "Warm light knits torn flesh back together."},
        "light": {"mana": 5, "turns": 10, "target": "self",
                  "desc": "The lantern blazes with unnatural brilliance."},
        "shield": {"mana": 8, "reduction": 0.5, "target": "self",
                   "desc": "A shimmering barrier of force surrounds the party."},
    }

    def cast_spell(self, spell_name: str, target_name: str = None) -> str:
        """
        Cast a spell with deterministic mechanical effects.

        Args:
            spell_name: Name of the spell (fireball, heal, light, shield).
            target_name: Optional target party member name (for heal).

        Returns:
            str: Result description.
        """
        spell_name = spell_name.lower().strip()
        spell = self.SPELL_REGISTRY.get(spell_name)
        if not spell:
            return f"Unknown spell: {spell_name}. Known spells: {', '.join(self.SPELL_REGISTRY.keys())}"

        # Find the caster (first mage, or party leader)
        caster = None
        for c in self.state.party:
            if c.char_class == "Mage":
                caster = c
                break
        if not caster:
            caster = self.state.party[0] if self.state.party else None
        if not caster:
            return "No one is alive to cast spells."

        # Mana check
        cost = spell["mana"]
        if caster.mana < cost:
            return f"{caster.name} lacks the mana to cast {spell_name} (need {cost}, have {caster.mana})."

        # Deduct mana
        caster.mana -= cost
        result = spell["desc"]

        # Apply effects
        if spell_name == "fireball":
            damage = spell["damage"]
            killed = []
            for enemy in list(self.state.enemies):
                if not enemy.is_invincible and self._dist(self.state.player_pos, enemy.pos) <= 3:
                    enemy.hp -= damage
                    if enemy.hp <= 0:
                        killed.append(enemy.name)
                        self.state.enemies.remove(enemy)
            if killed:
                result += f" {', '.join(killed)} {'is' if len(killed) == 1 else 'are'} consumed by the flames!"
            else:
                result += " The flames find no purchase."

        elif spell_name == "heal":
            heal_amt = spell["hp"]
            target = caster  # default to caster
            if target_name:
                for c in self.state.party:
                    if c.name.lower() == target_name.lower():
                        target = c
                        break
            old_hp = target.hp
            target.hp = min(target.max_hp, target.hp + heal_amt)
            healed = target.hp - old_hp
            result += f" {target.name} recovers {healed} HP."

        elif spell_name == "light":
            if "illuminated" not in caster.status_effects:
                caster.status_effects.append("illuminated")
            result += " Shadows recoil from the brilliance."

        elif spell_name == "shield":
            if "shielded" not in caster.status_effects:
                caster.status_effects.append("shielded")
            result += " The next blow will be halved."

        self.state.history.append(f"SPELL: {caster.name} casts {spell_name}! ({caster.mana}/{caster.max_mana} mana)")
        return result

    # ------------------------------------------------------------------ #
    # Utility                                                              #
    # ------------------------------------------------------------------ #

    def _dist(self, pos1: Tuple[int, int], pos2: Tuple[int, int]) -> int:
        """Manhattan distance between two grid positions."""
        return abs(pos1[0] - pos2[0]) + abs(pos1[1] - pos2[1])
