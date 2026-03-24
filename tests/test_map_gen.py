import pytest
from game.map_gen import WorldGenerator

def test_map_generation_level_1():
    generator = WorldGenerator((10, 10))
    walls, exits, items, enemies, npcs = generator.generate_level(1)

    # Outer walls + internal walls (Level 1 is sparse)
    assert len(walls) > 40
    # Exactly one exit per level
    assert len(exits) == 1
    # Items scale with level (3 + level = 4) + possible echo corpses from lore DB
    assert len(items) >= 4
    # Enemies: Mummy + Cobra + maybe Monkey = at least 2
    assert len(enemies) >= 2
    # Verify Cobra Sentinel spawns on L1
    enemy_names = {e.name for e in enemies}
    assert "Cobra Sentinel" in enemy_names

def test_map_generation_level_5():
    generator = WorldGenerator((10, 10))
    walls, exits, items, enemies, npcs = generator.generate_level(5)

    # Check for Golden Scarab win item
    has_scarab = any(i.name == "Golden Scarab" for i in items.values())
    assert has_scarab == True
    # Level 5 has minimal walls (open cavern with ring)
    assert len(walls) > 40  # Outer walls (40) + ring
    # Enemies: Mummy + 1 Shadow = 2 (minimal, space is the trap)
    assert len(enemies) >= 2
    # No NPCs deeply into the tomb
    assert len(npcs) == 0
