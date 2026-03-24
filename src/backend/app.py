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
from fastapi.responses import StreamingResponse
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
# Add src to path to allow importing framework/game/agents modules
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from game.scarab_engine import ScarabOfRaGame
from game.entities import Item
from agents.game_master import GameMasterAgent
from agents.writer_agent import WriterAgent
from agents.director import DirectorAgent
from agents.image_gen import ImageGenAgent
from agents.voice import VoiceAgent
from agentscope.message import Msg
from framework.lore import LORE_MANAGER, LoreEntry
from framework.agent_logger import GLOBAL_LOG
from framework import session_store
from framework.lmstudio_client import LMStudioClient
from framework.ws_manager import ws_manager
from game.events import GLOBAL_EVENT_BUS, GameEvent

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
# Section 3: Configuration & Service Links
# ==========================================

# Import centralized config — all IPs, paths, and feature flags live here.
from backend.config import cfg

if cfg.USE_MOCK_LLM:
    print(">>> MODE: MOCK LLM ACTIVE")
    LORE_MANAGER.set_config("http://localhost:9999/v1", use_mock=True)
else:
    print(f">>> LINKING TO BEAST (LM STUDIO) AT: {cfg.BEAST_API_BASE}")
    LORE_MANAGER.set_config(cfg.BEAST_API_BASE)

BEAST_CONFIG = cfg.BEAST_CONFIG

# ==========================================
# Section 4: Agent & Game Initialization
# ==========================================

# Director Agent (Narrative fallback)
director_agent = DirectorAgent(
    name="Director",
    model_config=BEAST_CONFIG,
    lore_path=cfg.LORE_PATH,
    sys_prompt="You are the Director. Narrate events for Scarab of Ra with scientific horror tone."
)

# Game Engine (Hard Physics)
print("Initializing Global Game Instance...")
game_instance = ScarabOfRaGame(
    director_agent=director_agent,
    model_config=BEAST_CONFIG,
    lore_path=cfg.LORE_PATH
)

# Image Generation Agent (ComfyUI — graceful offline fallback)
os.makedirs(cfg.ARTIFACTS_DIR, exist_ok=True)
print(f">>> LINKING TO COMFYUI AT: {cfg.COMFYUI_API_BASE}")
try:
    image_agent = ImageGenAgent(
        name="ImageGen",
        base_url=cfg.COMFYUI_API_BASE,
        output_dir=cfg.ARTIFACTS_DIR
    )
except Exception as e:
    print(f"WARNING: ComfyUI offline ({e}). Image generation disabled.")
    image_agent = None

# Writer Agent
writer_agent = WriterAgent(name="LeadWriter", model_config=BEAST_CONFIG)

# Voice Agent (Piper TTS — local CPU)
voice_agent = VoiceAgent(name="Voice", models_dir=cfg.PIPER_MODELS_DIR)

# Game Master Agent (orchestrates everything)
gm_agent = GameMasterAgent(
    name="GameMaster",
    model_config=BEAST_CONFIG,
    game_engine=game_instance,
    lore_path=cfg.LORE_PATH,
    director_agent=director_agent
)

# ==========================================
# Section 4.5: Event Bus & Banter Logic
# ==========================================
def handle_game_event(event: GameEvent):
    """
    Subscribes to core engine events (ItemPickedUp, PlayerDamaged)
    and prompts the WriterAgent to generate quick party banter.
    """
    # Wrap async generator in a task so engine doesn't block
    async def generate_banter():
        if not game_instance.state.party:
            return
            
        # Pick a random party member to speak
        import random
        speaker = random.choice(game_instance.state.party)
        
        prompt = (
            f"You are writing a single brief line of dialogue (1 sentence) for {speaker.name} "
            f"the {speaker.char_class}. Event: {event.type}. Details: {event.data}. "
            "React in character! Do NOT include quotes or action text, just the spoken words."
        )
        msg = Msg(name="System", content=prompt, role="user")
        
        # We use loop.run_in_executor like other endpoints or await directly
        try:
            # WriterAgent.reply is async
            response = await writer_agent.reply(msg)
            banter_text = response.content.replace('"', '').strip()
            
            # Broadcast the banter to UI
            await ws_manager.broadcast({
                "type": "party_banter",
                "character": speaker.name,
                "text": banter_text
            })
            
            # Optional: Add to history or generate audio
            game_instance.state.history.append(f"({speaker.name}): {banter_text}")
            
        except Exception as e:
            print(f"Failed to generate banter: {e}")

    # Fire background task
    try:
        loop = asyncio.get_running_loop()
        loop.create_task(generate_banter())
    except RuntimeError:
        # If no loop is running, we can't spawn it this way easily,
        # but under FastAPI there should always be a loop.
        pass

# Subscribe to events
GLOBAL_EVENT_BUS.subscribe("ItemDropped", handle_game_event)
GLOBAL_EVENT_BUS.subscribe("ItemPickedUp", handle_game_event)
GLOBAL_EVENT_BUS.subscribe("PlayerDamaged", handle_game_event)

# Static Mount for Audio/Visual Assets
os.makedirs(cfg.VOICE_OUTPUT_DIR, exist_ok=True)
os.makedirs(cfg.ARTIFACTS_DIR, exist_ok=True)
app.mount("/audio", StaticFiles(directory=cfg.VOICE_OUTPUT_DIR), name="voice_audio")
app.mount("/artifacts", StaticFiles(directory=cfg.ARTIFACTS_DIR), name="artifacts")

# Initialize LMStudio Client (for streaming endpoint)
lm_client = LMStudioClient()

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

class DropItemRequest(BaseModel):
    """Schema for dropping an item onto the map"""
    slot_index: int

class EquipItemRequest(BaseModel):
    """Schema for equipping an item to a character"""
    character_name: str
    slot_index: int
    equip_slot: str  # e.g 'main_hand', 'head'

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

class StreamChatRequest(BaseModel):
    """Schema for SSE streaming chat"""
    messages: List[Dict[str, str]]
    model: Optional[str] = None
    temperature: Optional[float] = None

class DefineObjectRequest(BaseModel):
    """Schema for adding a tagged definition"""
    name: str
    description: str
    tags: List[str]
    category: str = "object"
    
class CodeExecutionRequest(BaseModel):
    """Schema for Builder agent executing sandboxed python code"""
    code: str
    
# ==========================================
# Section 4: API Endpoints
# ==========================================

@app.get("/api/health")
async def health_check():
    """Fast startup check — used by Field Terminal and monitoring tools."""
    comfyui_status = "ONLINE" if image_agent else "OFFLINE"
    lore_file_exists = os.path.exists(cfg.LORE_PATH)
    return {
        "status": "OK",
        "beast_endpoint": cfg.BEAST_API_BASE,
        "beast_mode": "MOCK" if cfg.USE_MOCK_LLM else "LIVE",
        "comfyui": comfyui_status,
        "lore_file": "OK" if lore_file_exists else "MISSING",
        "voice_engine": "PIPER"
    }

@app.get("/api/system/status")
async def get_system_status():
    """Detailed service telemetry for dashboards."""
    return {
        "beast": "MOCK" if cfg.USE_MOCK_LLM else "ONLINE",
        "beast_endpoint": cfg.BEAST_API_BASE,
        "beast_model": cfg.BEAST_MODEL_NAME,
        "comfyui": "ONLINE" if image_agent else "OFFLINE",
        "lore_database": "ACTIVE",
        "voice_engine": "PIPER_LOCAL",
        "server_time": __import__('datetime').datetime.now().isoformat()
    }

@app.post("/api/lore/ingest")
async def ingest_lore(req: AddLoreRequest):
    """
    Ingest new lore into the RAG vector store.
    Designed for the NotebookLM pipeline: paste generated research, auto-embed.
    """
    try:
        entry = LoreEntry(
            title=req.title,
            content=req.content,
            tags=req.tags,
            author_id=req.author_id
        )
        LORE_MANAGER.add_entry(entry)
        GLOBAL_LOG.log("LoreAPI", f"Ingested: {req.title}", {"tags": req.tags})
        return {"status": "ok", "title": req.title, "chunk_count": 1}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/game/state")
async def get_game_state():
    """
    Retrieve the full current state of the game.
    """
    return game_instance.state.to_dict()

async def _handle_ws_action(websocket: WebSocket, data: dict):
    """
    Handle a player action received over WebSocket.
    Mirrors the logic of POST /api/game/action but responds via WS.
    """
    action = data.get("action", "").strip()
    if not action:
        await ws_manager.send_error(websocket, "Missing 'action' field")
        return

    user_msg = Msg(name="Player", content=action, role="user")
    old_level = game_instance.state.level

    # Route through Game Master Agent
    response_msg = await gm_agent(user_msg)

    if not action.startswith("move"):
        game_instance.state.history.append(f"GM: {response_msg.content}")

    # Check for level transition (image hook)
    new_level = game_instance.state.level
    if new_level > old_level and image_agent is not None:
        async def generate_and_push_image(lvl: int):
            try:
                await ws_manager.broadcast({"type": "generating_visuals"})
                prompt = (
                    f"1920s archaeological expedition, dark stone corridor, "
                    f"descending deeper into an ancient egyptian pyramid, eerie lighting, "
                    f"level {lvl}, scientific horror, highly detailed digital painting"
                )
                i_msg = Msg(name="System", content=prompt, role="user")
                i_res = await asyncio.get_event_loop().run_in_executor(None, image_agent, i_msg)
                if i_res.metadata and "image_file" in i_res.metadata:
                    await ws_manager.broadcast({
                        "type": "image_update",
                        "url": f"/artifacts/{os.path.basename(i_res.metadata['image_path'])}"
                    })
            except Exception as e:
                print(f"Image generation failed: {e}")
        asyncio.create_task(generate_and_push_image(new_level))

    # Trigger async Voice generation
    async def generate_and_push_audio(text: str):
        try:
            v_msg = Msg(name="GM", content=text, role="user", metadata={"speaker": "game_master"})
            v_res = await asyncio.get_event_loop().run_in_executor(None, voice_agent, v_msg)
            if v_res.metadata and "audio_file" in v_res.metadata:
                await ws_manager.broadcast({
                    "type": "audio_play",
                    "url": f"/audio/{v_res.metadata['audio_file']}"
                })
        except Exception as e:
            print(f"Voice generation failed: {e}")
    asyncio.create_task(generate_and_push_audio(response_msg.content))

    new_state = game_instance.state.to_dict()

    # Send action result directly to the requesting client
    await ws_manager.send_json(websocket, {
        "type": "action_result",
        "message": response_msg.content,
        "state": new_state
    })

    # Broadcast updated state to ALL clients (spectators, admin panels, etc.)
    await ws_manager.broadcast({
        "type": "state_update",
        "state": new_state
    })

# Register the action handler with the WS manager
ws_manager.on("action", _handle_ws_action)

@app.websocket("/ws/game")
async def websocket_endpoint(websocket: WebSocket):
    await ws_manager.connect(websocket)
    try:
        # Send initial state on connection
        await ws_manager.send_json(websocket, {
            "type": "state_update",
            "state": game_instance.state.to_dict()
        })
        # Main message loop — route all incoming messages through the manager
        while True:
            raw = await websocket.receive_text()
            await ws_manager.handle_message(websocket, raw)
    except Exception as e:
        pass
    finally:
        await ws_manager.disconnect(websocket)

@app.post("/api/game/action")
async def post_action(req: ActionRequest):
    """
    Submit a player action (e.g., 'move north').
    Now routed through the Game Master Agent for intelligence.
    """
    user_msg = Msg(name="Player", content=req.action, role="user")
    # Record current level to detect transitions
    old_level = game_instance.state.level

    # The agent handles both game logic and conversation
    response_msg = await gm_agent(user_msg)
    
    # Append to history for the log
    if not req.action.startswith("move"):
        game_instance.state.history.append(f"GM: {response_msg.content}")

    # Check for level transition (image hook)
    new_level = game_instance.state.level
    if new_level > old_level and image_agent is not None:
        async def generate_and_push_image(lvl: int):
            try:
                # Tell frontend we are currently "dreaming" up the next background
                await ws_manager.broadcast({"type": "generating_visuals"})
                
                # Dynamic prompt based on depth
                prompt = f"1920s archaeological expedition, dark stone corridor, descending deeper into an ancient egyptian pyramid, eerie lighting, level {lvl}, scientific horror, highly detailed digital painting"
                i_msg = Msg(name="System", content=prompt, role="user")
                i_res = await asyncio.get_event_loop().run_in_executor(None, image_agent, i_msg)
                
                if i_res.metadata and "image_file" in i_res.metadata:
                    await ws_manager.broadcast({
                        "type": "image_update",
                        "url": f"/artifacts/{os.path.basename(i_res.metadata['image_path'])}"
                    })
            except Exception as e:
                print(f"Image generation failed: {e}")
        asyncio.create_task(generate_and_push_image(new_level))

    # Trigger async Voice generation
    async def generate_and_push_audio(text: str):
        try:
            v_msg = Msg(name="GM", content=text, role="user", metadata={"speaker": "game_master"})
            v_res = await asyncio.get_event_loop().run_in_executor(None, voice_agent, v_msg)
            if v_res.metadata and "audio_file" in v_res.metadata:
                await ws_manager.broadcast({
                    "type": "audio_play",
                    "url": f"/audio/{v_res.metadata['audio_file']}"
                })
        except Exception as e:
            print(f"Voice generation failed: {e}")
            
    asyncio.create_task(generate_and_push_audio(response_msg.content))

    
    new_state = game_instance.state.to_dict()
    
    # Broadcast to all websocket clients
    await ws_manager.broadcast({
        "type": "state_update",
        "state": new_state
    })
    
    return {
        "message": response_msg.content,
        "state": new_state
    }

# ==========================================
# Section 4b: Tool & Game Action Endpoints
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

class GenerateCharacterRequest(BaseModel):
    name: str
    char_class: str
    tone: str = "Tragic"

@app.post("/api/writer/generate")
async def generate_character_details(req: GenerateCharacterRequest):
    """
    Generate backstory and personality for a character.
    """
    prompt = f"Name: {req.name}\nClass: {req.char_class}\nTone: {req.tone}"
    msg = Msg(name="User", content=prompt, role="user")
    
    # Run in threadpool if needed (WriterAgent is async but wrapped)
    # Actually WriterAgent.reply is async, so we await it
    response = await writer_agent.reply(msg)
    
    try:
        data = json.loads(response.content)
        return data
    except json.JSONDecodeError:
        return {"error": "Failed to generate valid JSON", "raw": response.content}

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

@app.post("/api/game/inventory/drop")
async def drop_inventory_item(req: DropItemRequest):
    """
    Drop an item from the shared inventory onto the map.
    """
    try:
        game_instance.drop_item(req.slot_index)
        return {"message": "Dropped item", "state": game_instance.state.to_dict()}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/api/game/inventory/equip")
async def equip_inventory_item(req: EquipItemRequest):
    """
    Equip an item from inventory to a character slot.
    """
    try:
        game_instance.equip_item(req.character_name, req.slot_index, req.equip_slot)
        return {"message": f"Equipped to {req.character_name}", "state": game_instance.state.to_dict()}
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
# Section 5: Lore, Writer & Game Persistence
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

@app.post("/api/game/pause")
async def pause_game():
    game_instance.state.status = "PAUSED"
    return {"message": "Game Paused", "state": game_instance.state.to_dict()}

@app.post("/api/game/resume")
async def resume_game():
    game_instance.state.status = "RUNNING"
    return {"message": "Game Resumed", "state": game_instance.state.to_dict()}

@app.post("/api/game/reset")
async def reset_game():
    game_instance.reset_game()
    return {"message": "Game Reset", "state": game_instance.state.to_dict()}

@app.post("/api/game/buy")
async def buy_item(req: BuyItemRequest):
    """
    Buy an item from a shop.
    """
    # 1. Check Gold
    if game_instance.state.gold < req.cost:
        raise HTTPException(status_code=400, detail="Not enough gold")
    
    # 2. Check Inventory Space
    # Item is already imported at module level from game.entities
    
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

# ==========================================
# Section 6: Streaming, Session & Definitions
# ==========================================

@app.post("/api/chat/stream")
async def stream_chat(req: StreamChatRequest):
    """
    SSE streaming proxy — forwards messages through LMStudioClient
    and yields tokens as server-sent events for real-time display.
    """
    async def event_generator():
        try:
            async for token in lm_client.chat_stream(
                messages=req.messages,
                model=req.model,
                temperature=req.temperature,
            ):
                yield f"data: {json.dumps({'token': token})}\n\n"
            yield "data: [DONE]\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'error': str(e)})}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@app.get("/api/session/{session_id}")
async def get_session_history(session_id: str, limit: int = 50):
    """Retrieve conversation history for a session."""
    return {"messages": session_store.get_history(session_id, limit=limit)}


@app.delete("/api/session/{session_id}")
async def clear_session(session_id: str):
    """Clear conversation history for a session (New Chat)."""
    session_store.clear_session(session_id)
    return {"message": f"Session {session_id} cleared"}


@app.get("/api/definitions")
async def get_definitions(query: str = "", category: str = ""):
    """Search tagged object/concept definitions."""
    return session_store.search_definitions(query=query, category=category)


@app.post("/api/definitions")
async def add_definition(req: DefineObjectRequest):
    """Create or update a tagged definition."""
    session_store.define_object(req.name, req.description, req.tags, req.category)
    return {"message": f"Defined '{req.name}'", "name": req.name}


@app.get("/api/agent/events")
async def get_agent_events(after: int = 0, limit: int = 50):
    """Retrieve persistent agent events from SQLite."""
    return {"events": session_store.get_agent_events(after_id=after, limit=limit)}

@app.get("/api/admin/logs")
async def get_admin_logs(after: int = 0, limit: int = 100):
    """Paginated agent event log for the Admin panel. Polls via ?after=<last_id>."""
    events = session_store.get_agent_events(after_id=after, limit=limit)
    # Also include in-memory GLOBAL_LOG entries for real-time visibility
    memory_logs = GLOBAL_LOG.get_logs(after_id=after) if hasattr(GLOBAL_LOG, "get_logs") else []
    return {"events": events, "memory_logs": memory_logs}

@app.post("/api/agent/code/run")
async def run_agent_code(req: CodeExecutionRequest):
    """Execute arbitrary Python code for the Builder Agent sandbox."""
    import subprocess
    sandbox_dir = os.path.join(os.path.dirname(__file__), "..", "..", "data", "sandbox")
    os.makedirs(sandbox_dir, exist_ok=True)
    temp_file = os.path.join(sandbox_dir, "temp.py")
    
    with open(temp_file, "w") as f:
        f.write(req.code)
        
    try:
        result = subprocess.run(
            [sys.executable, temp_file],
            capture_output=True,
            text=True,
            timeout=10
        )
        return {
            "stdout": result.stdout,
            "stderr": result.stderr,
            "exit_code": result.returncode
        }
    except subprocess.TimeoutExpired:
        return {"error": "Execution timed out after 10 seconds"}
    except Exception as e:
        return {"error": str(e)}

# ==========================================
# Section 7: MCP Skills Mount & Static Files
# ==========================================

# Mount FastMCP sub-app BEFORE the static catch-all
# LM Studio discovers tools at http://<hub>:8000/mcp/sse
try:
    from framework.mcp_skills import mcp_server, MCP_AVAILABLE
    if MCP_AVAILABLE and mcp_server:
        mcp_http = mcp_server.http_app(path="/mcp")
        app.mount("/mcp", mcp_http)
        print("MCP Skills server mounted at /mcp")
    else:
        print("MCP Skills unavailable (fastmcp not installed)")
except Exception as e:
    print(f"MCP mount failed: {e}")

# Serve Frontend (static catch-all — MUST be last mount)
frontend_path = os.path.join(os.path.dirname(__file__), '..', 'frontend', 'public')
if os.path.exists(frontend_path):
    app.mount("/", StaticFiles(directory=frontend_path, html=True), name="static")
    print(f"Frontend mounted at root from: {frontend_path}")
else:
    print(f"Warning: Frontend path {frontend_path} not found. UI will not be accessible.")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
