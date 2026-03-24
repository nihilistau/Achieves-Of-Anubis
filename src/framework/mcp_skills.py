"""
MCP Skills Server — Tool Discovery Layer
=========================================

This FastMCP server exposes our game's internal capabilities as
"skills" that LM Studio can discover and invoke via the MCP protocol.

When mounted as a sub-app of FastAPI, LM Studio connects via SSE and
the loaded model can call these tools autonomously during inference.

Architecture Role:
    LM Studio ← MCP Protocol (SSE) → This Server → Game Engine / ComfyUI / Voice / Lore

Exposed Skills:
    Tools (actions the LLM can invoke):
        - generate_image:      Queue a ComfyUI image generation
        - generate_speech:     Synthesize speech via CosyVoice
        - search_lore:         Query the knowledge base
        - execute_game_action: Send a command to the game engine
        - define_object:       Add a tagged definition to the database
        - get_game_state:      Read current game state

    Resources (data the LLM can read):
        - game://state         Current game state snapshot
        - lore://entries       All lore entries
        - config://settings    System configuration

Setup:
    This module is imported by app.py and mounted at /mcp:
        from framework.mcp_skills import mcp_server
        app.mount("/mcp", mcp_server.http_app(path="/mcp"))

    LM Studio mcp.json:
        { "scarab-skills": { "url": "http://<hub-ip>:8000/mcp/sse" } }
"""

import os
import json
import logging
from typing import List, Optional

logger = logging.getLogger(__name__)

# Lazy import — FastMCP may not be installed in all environments
try:
    from fastmcp import FastMCP
    MCP_AVAILABLE = True
except ImportError:
    MCP_AVAILABLE = False
    logger.warning("fastmcp not installed. MCP skills will be unavailable. Install with: pip install fastmcp")


# ==========================================================================
# Section 1: Server Instance
# ==========================================================================

if MCP_AVAILABLE:
    mcp_server = FastMCP("ScarabSkills")
else:
    mcp_server = None


# ==========================================================================
# Section 2: Tool Definitions (Actions the LLM can invoke)
# ==========================================================================

if MCP_AVAILABLE:

    @mcp_server.tool()
    def search_lore(query: str, limit: int = 3) -> str:
        """
        Search the Scarab of Ra knowledge base for lore entries.
        Use this when the player asks about history, locations, enemies, or spells.

        Args:
            query: Search terms (e.g. "Mirror Pool", "Hollow Ones", "fire spells")
            limit: Maximum number of results to return

        Returns:
            Formatted lore entries with titles and content.
        """
        from framework.lore import LORE_MANAGER

        entries = LORE_MANAGER.retrieve(query, limit=limit)
        if not entries:
            return "No relevant lore found."

        result = []
        for entry in entries:
            result.append(f"**[{entry.title}]** (tags: {', '.join(entry.tags)})\n{entry.content}")
        return "\n\n---\n\n".join(result)

    @mcp_server.tool()
    def get_game_state() -> str:
        """
        Retrieve the current game state including player position,
        party members, inventory, and recent history.
        Use this to understand what's happening in the game right now.

        Returns:
            JSON string of the current game state.
        """
        # We import lazily to avoid circular imports during startup
        try:
            from backend.app import game_instance
            state = game_instance.state.to_dict()
            return json.dumps(state, indent=2, default=str)
        except Exception as e:
            return f"Error reading game state: {e}"

    @mcp_server.tool()
    def execute_game_action(action: str) -> str:
        """
        Execute a game action (e.g. 'move north', 'look', 'cast fireball').
        The action is processed by the game engine and returns the result.

        Args:
            action: The command to execute (e.g. "move north", "look", "rest")

        Returns:
            The game engine's response describing what happened.
        """
        try:
            from backend.app import game_instance
            result = game_instance.process_action(action)
            return result
        except Exception as e:
            return f"Action failed: {e}"

    @mcp_server.tool()
    def generate_image(prompt: str, negative_prompt: str = "blurry, low quality, watermark") -> str:
        """
        Generate an image using ComfyUI on the Beast server.
        Use this to create visual assets for scenes, items, or characters.

        Args:
            prompt:          Description of the image to generate.
            negative_prompt: Things to avoid in the image.

        Returns:
            Path to the saved image file, or an error message.
        """
        try:
            from framework.comfyui_generator import ImageGenerator

            workflow_path = os.path.join(
                os.path.dirname(__file__), "..", "..", "workflows", "generate_Image.json"
            )
            from backend.config import cfg
            # Strip protocol for ImageGenerator which expects host:port
            comfy_server = cfg.COMFYUI_API_BASE.replace("http://", "").replace("https://", "")
            gen = ImageGenerator(workflow_path=workflow_path, server=comfy_server)
            results = gen.generate(positive_prompt=prompt, negative_prompt=negative_prompt)

            output_dir = os.path.join(os.path.dirname(__file__), "..", "..", "artifacts")
            saved = gen.save_images(results, output_dir)
            return f"Image saved: {', '.join(saved)}"

        except Exception as e:
            return f"Image generation failed: {e}"

    @mcp_server.tool()
    def generate_speech(text: str, speaker: str = "default") -> str:
        """
        Synthesize speech from text using CosyVoice TTS.
        Use this to give voice to characters or narrate events.

        Args:
            text:    The text to speak.
            speaker: Voice profile name (e.g. "narrator", "merchant").

        Returns:
            Path to the audio file, or status message.
        """
        try:
            from framework.cosyvoice_generator import CosyVoiceGenerator

            from backend.config import cfg
            cosyvoice_server = cfg.COSYVOICE_API_BASE.replace("http://", "").replace("https://", "")
            tts = CosyVoiceGenerator(server=cosyvoice_server)
            result = tts.synthesize(text=text, speaker=speaker)
            return f"Audio generated: {result}"

        except Exception as e:
            return f"Speech generation failed: {e}"

    @mcp_server.tool()
    def define_object(
        name: str,
        description: str,
        tags: str,
        category: str = "object"
    ) -> str:
        """
        Create or update a tagged definition in the system database.
        Use this to catalog game objects, locations, concepts, or characters.

        Args:
            name:        Object name (e.g. "Obsidian Hall")
            description: What it is and what it does.
            tags:        Comma-separated tags (e.g. "location,dungeon,dangerous")
            category:    One of: object, location, concept, character

        Returns:
            Confirmation message.
        """
        from framework.session_store import define_object as db_define
        tag_list = [t.strip() for t in tags.split(",")]
        db_define(name, description, tag_list, category)
        return f"Defined '{name}' [{category}] with tags: {tags}"


    # ==================================================================
    # Section 3: Resource Definitions (Data the LLM can read)
    # ==================================================================

    @mcp_server.resource("game://state")
    def resource_game_state() -> str:
        """Current snapshot of the game state as JSON."""
        try:
            from backend.app import game_instance
            return json.dumps(game_instance.state.to_dict(), indent=2, default=str)
        except Exception as e:
            return f"Error: {e}"

    @mcp_server.resource("lore://entries")
    def resource_lore_entries() -> str:
        """All lore entries in the knowledge base."""
        from framework.lore import LORE_MANAGER
        entries = LORE_MANAGER.entries
        return json.dumps(
            [{"title": e.title, "content": e.content, "tags": e.tags} for e in entries],
            indent=2
        )

    @mcp_server.resource("config://settings")
    def resource_config() -> str:
        """Current system configuration."""
        from backend.config import cfg
        return json.dumps({
            "beast_url": cfg.BEAST_API_BASE,
            "comfyui_url": cfg.COMFYUI_API_BASE,
            "cosyvoice_url": cfg.COSYVOICE_API_BASE,
            "mcp_protocol": "v1",
            "framework": "AgentScope + FastMCP",
        }, indent=2)
