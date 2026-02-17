"""
Scarab of Ra - Backend API
==========================

This FastAPI application serves as the bridge between:
1. The Game Engine (Local Python Logic)
2. The Agent System (AgentScope / LLMs)
3. The Frontend Canvas (React/HTML Interface)

Run with: uvicorn src.backend.app:app --reload
"""

from fastapi import FastAPI, WebSocket, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
import sys
import os
import asyncio
import json

# ==========================================
# Section 1: Path & Imports
# ==========================================
# Add src to path to allow importing 'game.engine'
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from game.scarab_engine import ScarabOfRaGame, Item
from agents.game_master import GameMasterAgent
from framework.director import DirectorAgent
from agents.image_gen import ImageGenAgent
from agents.voice import VoiceAgent
from agentscope.message import Msg
from framework.lore import LORE_MANAGER, LoreEntry

# ==========================================
# Section 2: App Initialization
# ==========================================

app = FastAPI(
    title="Scarab of Ra API",
    description="Backend for the Agentic Roguelike System",
    version="0.1.0"
)

# CORS (Cross-Origin Resource Sharing)
# IMPORTANT: This allows the frontend (running on browser) to talk to this backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # Allow all for development convenience
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ==========================================
# Section 3: Global State
# ==========================================

# Global Game Instance (Singleton for prototype)
# print("Initializing Global Game Instance...")
# game_instance = ScarabOfRaGame()

# Configuration for Beast (LM Studio)
USE_MOCK_LLM = True  # Set to False to connect to real Beast

if USE_MOCK_LLM:
    print("Using Mock LLM Mode for speed/offline dev")
    BEAST_CONFIG = {
        "config_name": "mock_llm",
        "model_type": "openai_chat", # We'll just catch the error and use fallback
        "api_base": "http://localhost:9999/v1", # Dummy URL to force fail fast
        "api_key": "mock",
        "model_name": "mock-model",
        "generate_args": {"timeout": 1} # Try to fail fast
    }
    LORE_MANAGER.set_config("http://localhost:9999/v1/embeddings", use_mock=True)
else:
    BEAST_CONFIG = {
        "config_name": "local_llm",
        "model_type": "openai_chat",
        "api_base": "http://192.168.8.180:1234/v1",
        "api_key": "YOUR_API_KEY",
        "model_name": "qwen/qwen3-vl-8b",
        "generate_args": {"temperature": 0.7}
    }
    LORE_MANAGER.set_config("http://192.168.8.180:1234/v1/embeddings")

# Initialize Game Master Agent
# Ensure lore path is correct relative to this file
LORE_PATH = os.path.join(os.path.dirname(__file__), '..', '..', 'docs', 'lore', 'legend.md')

# Initialize Director Agent
director_agent = DirectorAgent(
    name="Director",
    model_config=BEAST_CONFIG,
    lore_path=LORE_PATH,
    sys_prompt="You are the Director." # Added sys_prompt as DirectorAgent probably needs it
)

# Global Game Instance (Singleton for prototype)
print("Initializing Global Game Instance...")
# Pass the director agent to the game engine
game_instance = ScarabOfRaGame(director_agent=director_agent)

# Initialize Image Gen Agent
ARTIFACTS_DIR = os.path.join(os.path.dirname(__file__), '..', '..', 'artifacts')
if not os.path.exists(ARTIFACTS_DIR):
    os.makedirs(ARTIFACTS_DIR)

image_agent = ImageGenAgent(
    name="ImageGen",
    base_url="http://192.168.8.180:8188", # Beast ComfyUI
    output_dir=ARTIFACTS_DIR
)

# Initialize Voice Agent
voice_agent = VoiceAgent(
    name="Voice",
    tts_url="http://192.168.8.180:9233" # Beast default CosyVoice port
)

# Initialize Game Master Agent with Director
gm_agent = GameMasterAgent(
    name="GameMaster",
    model_config=BEAST_CONFIG,
    game_engine=game_instance,
    lore_path=LORE_PATH,
    director_agent=director_agent
)

# Data Models
class ActionRequest(BaseModel):
    """Schema for player actions sent from frontend"""
    action: str

class ImageRequest(BaseModel):
    """Schema for image generation requests"""
    prompt: str

class VoiceRequest(BaseModel):
    """Schema for text-to-speech requests"""
    text: str
    speaker: str = "default"

class RecruitRequest(BaseModel):
    """Schema for recruiting a new character"""
    name: str
    char_class: str

class SwapInventoryRequest(BaseModel):
    """Schema for moving items in inventory"""
    from_slot: int
    to_slot: int

class UpdateCharacterRequest(BaseModel):
    """Schema for updating character details (The Writer's Room)"""
    name: str  # Identify by name for now (should be ID later)
    # Optional fields to update
    age: Optional[int] = None
    sex: Optional[str] = None
    alignment: Optional[str] = None
    appearance: Optional[str] = None
    backstory: Optional[str] = None
    personality: Optional[str] = None # Comma-separated for simplicity in UI

class AddLoreRequest(BaseModel):
    title: str
    content: str
    tags: List[str]
    author_id: str = "system"

class AddWriterRequest(BaseModel):
    name: str
    style: str
    description: str

class BuyItemRequest(BaseModel):
    """Schema for buying an item from an NPC"""
    item_name: str
    cost: int
    icon: str
    
# ==========================================
# Section 4: API Endpoints
# ==========================================

@app.get("/api/game/state")
async def get_game_state():
    """
    Retrieve the full current state of the game.
    Used for polling updates on the frontend.
    """
    return game_instance.state.to_dict()

@app.post("/api/game/action")
async def post_action(req: ActionRequest):
    """
    Submit a player action (e.g., 'move north').
    Now routed through the Game Master Agent for intelligence.
    """
    user_msg = Msg(name="Player", content=req.action, role="user")
    
    # The agent handles both game logic and conversation
    response_msg = await gm_agent(user_msg)
    
    # Append to history for the log (User action is already implicit, but we can log it)
    # The engine logs successful moves, but we want the agent's narrative too.
    # We might need to sync the agent's narrative back to the engine history or just return it.
    
    # Update engine history manually if it's a chat message
    if not req.action.startswith("move"):
        game_instance.state.history.append(f"GM: {response_msg.content}")
    
    return {
        "message": response_msg.content,
        "state": game_instance.state.to_dict()
    }

# ==========================================
# Section 5: Static File Serving (Frontend)
# ==========================================

@app.post("/api/tools/image")
async def generate_image(req: ImageRequest):
    """
    Generate an image via ComfyUI (Beast).
    Example prompt: 'ancient tomb with glowing hieroglyphs'
    """
    user_msg = Msg(name="User", content=req.prompt, role="user")
    
    # Run in threadpool to avoid blocking event loop
    # agent call is synchronous
    loop = asyncio.get_event_loop()
    response_msg = await loop.run_in_executor(None, image_agent, user_msg)
    
    return {"message": response_msg.content}

@app.post("/api/tools/tts")
async def generate_speech(req: VoiceRequest):
    """
    Generate speech via CosyVoice (Beast).
    """
    user_msg = Msg(name="User", content=req.text, role="user", metadata={"speaker": req.speaker})
    
    # Run in threadpool
    loop = asyncio.get_event_loop()
    response_msg = await loop.run_in_executor(None, voice_agent, user_msg)
    
    return {"message": response_msg.content}

@app.post("/api/game/recruit")
async def recruit_character(req: RecruitRequest):
    """
    Recruit a new party member.
    """
    result = game_instance.recruit_member(req.name, req.char_class)
    game_instance.state.history.append(f"System: {result}")
    
    return {
        "message": result,
        "state": game_instance.state.to_dict()
    }

@app.post("/api/game/inventory/swap")
async def swap_inventory(req: SwapInventoryRequest):
    """
    Swap items in the shared inventory.
    """
    # Simple logic: assume inventory is a list and we swap indices
    # This requires engine support, but for now we manipulate GameState directly if possible
    # Or add method to engine.
    try:
        game_instance.swap_inventory(req.from_slot, req.to_slot)
        return {"message": "Swapped", "state": game_instance.state.to_dict()}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/api/game/character/update")
async def update_character(req: UpdateCharacterRequest):
    """
    Update character details from the Writer's Room.
    """
    data = req.dict(exclude_unset=True)
    result = game_instance.update_character(req.name, data)
    # game_instance.state.history.append(f"System: {result}") # Optional logging
    
    return {
        "message": result,
        "state": game_instance.state.to_dict()
    }

# ==========================================
# Section 5: Lore & Writer Endpoints
# ==========================================

@app.get("/api/lore")
async def get_lore(query: str = ""):
    if query:
        return LORE_MANAGER.retrieve(query, limit=10)
    return LORE_MANAGER.entries

@app.post("/api/lore")
async def add_lore(req: AddLoreRequest):
    entry = LORE_MANAGER.add_entry(req.title, req.content, req.tags, req.author_id)
    return entry

@app.get("/api/writers")
async def get_writers():
    return LORE_MANAGER.writers

@app.post("/api/writers")
async def add_writer(req: AddWriterRequest):
    import uuid
    # WriterPersona is a simple dict or dataclass from lore module
    # We will just append to the list for now
    persona = {
        "id": f"w_{str(uuid.uuid4())[:8]}",
        "name": req.name,
        "style": req.style,
        "description": req.description
    }
    LORE_MANAGER.writers.append(persona)
    return persona

@app.post("/api/game/save")
async def save_game():
    game_instance.state.save_to_file()
    return {"message": "Game Saved"}

@app.post("/api/game/load")
async def load_game():
    try:
        if game_instance.state.load_from_file():
            return {"message": "Game Loaded", "state": game_instance.state.to_dict()}
    except Exception as e:
        print(f"Load Error: {e}")
    return {"message": "Load Failed"}

@app.post("/api/game/buy")
async def buy_item(req: BuyItemRequest):
    """
    Buy an item from a shop.
    """
    # 1. Check Gold
    if game_instance.state.gold < req.cost:
        raise HTTPException(status_code=400, detail="Not enough gold")
    
    # 2. Check Inventory Space
    from game.engine import Item
    
    # Find empty slot
    slot = -1
    for i in range(len(game_instance.state.inventory)):
        if game_instance.state.inventory[i] is None:
            slot = i
            break
            
    if slot == -1:
         raise HTTPException(status_code=400, detail="Inventory full")
         
    # 3. Transact
    game_instance.state.gold -= req.cost
    
    # Create item (Generic for now based on name/icon)
    # Ideally the shop would pass an ID, but name/icon is fine for prototype
    new_item = Item(req.item_name, "Shop Item", "Purchased from merchant", req.icon)
    game_instance.state.inventory[slot] = new_item
    
    game_instance.state.history.append(f"System: Bought {req.item_name} for {req.cost}g")
    
    return {
        "message": f"Bought {req.item_name}",
        "state": game_instance.state.to_dict()
    }

# Serve Frontend directly from this API for simplicity
# Access at http://localhost:8000/
# Frontend was moved to src/frontend/public
frontend_path = os.path.join(os.path.dirname(__file__), '..', 'frontend', 'public')
if os.path.exists(frontend_path):
    app.mount("/", StaticFiles(directory=frontend_path, html=True), name="static")
    print(f"Frontend mounted at root from: {frontend_path}")
else:
    print(f"Warning: Frontend path {frontend_path} not found. UI will not be accessible.")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
