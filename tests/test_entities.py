import pytest
from game.entities import Item, Character, Enemy, NPC

def test_character_initialization():
    char = Character(name="Hero", char_class="Warrior")
    assert char.name == "Hero"
    assert char.hp == 100
    assert char.food == 100

def test_character_serialization():
    char = Character(name="Mage", char_class="Wizard", mana=120, max_mana=120)
    data = char.to_dict()
    assert data["name"] == "Mage"
    assert data["class"] == "Wizard"
    assert data["stats"]["mana"] == 120
    
def test_npc_shop_serialization():
    npc = NPC(name="Merchant")
    sword = Item(name="Iron Sword", type="Weapon", description="Sharp")
    npc.shop_inventory.append(sword)
    
    data = npc.to_dict()
    assert "shop_inventory" in data
    assert len(data["shop_inventory"]) == 1
    assert data["shop_inventory"][0]["name"] == "Iron Sword"
