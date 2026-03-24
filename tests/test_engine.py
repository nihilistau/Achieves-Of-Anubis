import pytest
import os
import sys

from game.scarab_engine import ScarabOfRaGame
from game.entities import Item, Character

def test_initialization():
    game = ScarabOfRaGame()
    assert game.state.level == 1
    assert len(game.state.party) == 4
    assert len(game.state.exits) == 1

def test_movement_collision():
    game = ScarabOfRaGame()
    # Find a wall
    wall_pos = list(game.state.walls)[0]
    # Teleport player next to wall
    game.state.player_pos = (wall_pos[0], wall_pos[1]-1)
    
    res = game.move("south") # Should bump into wall at (x, y)
    assert "bump" in res.lower()

def test_inventory_pickup():
    game = ScarabOfRaGame()
    # Remove walls to ensure we don't bump into them
    game.state.walls = set()
    # Place item
    game.state.ground_items[(5,5)] = Item("TestItem", "Misc", "Desc")
    game.state.player_pos = (4,5)
    
    game.move("east")
    assert any(i and i.name == "TestItem" for i in game.state.inventory)

def test_save_load_security():
    game = ScarabOfRaGame()
    with pytest.raises(ValueError):
        game.state.load_from_file("../../../etc/passwd")

def test_combat_damage_and_death():
    game = ScarabOfRaGame()
    # Clear existing enemies to isolate the test
    game.state.enemies = []
    from game.entities import Enemy
    enemy = Enemy(name="TestEnemy", hp=10, damage=50)
    enemy.pos = (5, 6)
    enemy.spawn_turn = 0
    game.state.enemies.append(enemy)

    # Place player adjacent but OUTSIDE the (x<3, y<3) safe zone
    game.state.player_pos = (5, 5)

    # Process turn (enemy should attack)
    leader_hp_before = game.state.party[0].hp
    game._process_enemies()

    assert game.state.party[0].hp == leader_hp_before - 50
    assert any("TestEnemy attacks!" in log for log in game.state.history)

def test_resource_depletion():
    game = ScarabOfRaGame()
    
    char = game.state.party[0]
    char.food = 2
    char.drink = 2
    
    # Fast forward 5 turns
    game.state.turn_count = 5
    game._update_survival_stats()
    
    assert char.food == 1
    assert char.drink == 1
    
    # Fast forward to 0
    game.state.turn_count = 10
    game._update_survival_stats()
    
    assert char.food == 0
    assert char.drink == 0
    
    hp_before = char.hp
    # Take damage from starvation
    game.state.turn_count = 15
    game._update_survival_stats()
    
    assert char.hp == hp_before - 2

@pytest.mark.asyncio
async def test_spellcasting():
    game = ScarabOfRaGame()
    # Mock the council so we don't make real LLM calls and have predictable output
    game.council.deliberate = lambda action, context: f"Mocked narrative for casting {context.get('spell')}"
    res = await game.process_action_async("cast Fireball")
    # Verify narrative includes casting text
    assert isinstance(res, str)
    assert any("fireball" in log.lower() for log in game.state.history)
