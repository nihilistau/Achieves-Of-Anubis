import pytest
import os
import sys

# src is already in pythonpath via pytest.ini
from game.scarab_engine import ScarabOfRaGame, Item, Character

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
    # Place item
    game.state.ground_items[(5,5)] = Item("TestItem", "Misc", "Desc")
    game.state.player_pos = (4,5)
    
    game.move("east")
    assert any(i and i.name == "TestItem" for i in game.state.inventory)

def test_save_load_security():
    game = ScarabOfRaGame()
    with pytest.raises(ValueError):
        game.state.load_from_file("../../../etc/passwd")
