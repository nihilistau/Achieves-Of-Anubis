import pytest
from game.scarab_engine import ScarabOfRaGame, GameState
from game.entities import Character, Enemy

def test_poison_damage_tick():
    game = ScarabOfRaGame()
    # Clear enemies so movement doesn't trigger combat
    game.state.enemies = []
    game.state.walls = set()
    # Move player out of safe zone and away from edge
    game.state.player_pos = (5, 5)
    player = game.state.party[0]

    # Manually poison the player
    player.status_effects.append("poisoned")
    initial_hp = player.hp

    # Trigger a survival update via move
    game.move("south")

    # Player should have taken 1 poison damage
    assert player.hp == initial_hp - 1

def test_poison_death():
    game = ScarabOfRaGame()
    player = game.state.party[0]
    player.hp = 1
    player.status_effects.append("poisoned")

    game._update_survival_stats()

    assert player.hp == 0

def test_enemy_poison_chance():
    game = ScarabOfRaGame()
    # Clear all enemies
    game.state.enemies = []
    # Move out of safe zone
    game.state.player_pos = (5, 5)
    player = game.state.party[0]

    # Create a generic enemy (not Cobra/Mummy/Shadow/Scorpion) with 25% poison
    guardian = Enemy(name="Guardian", pos=(5, 6), damage=0, spawn_turn=0)
    game.state.enemies = [guardian]

    # We might need to run multiple turns to hit the 25% chance
    poisoned = False
    for _ in range(100):
        player.status_effects = []  # Reset each attempt
        game._enemy_attack(guardian, game.state.player_pos)
        if "poisoned" in player.status_effects:
            poisoned = True
            break

    assert poisoned == True
