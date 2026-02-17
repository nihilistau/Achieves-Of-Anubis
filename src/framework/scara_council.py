"""
Narrative Council Framework
===========================

This module implements the "Narrative Council" pattern, a key architectural component
of the AgentScope Game Framework. It acts as the bridge between the deterministic
"Hard Engine" (Game Logic) and the probabilistic "Soft Engine" (LLM Narrative).

Architectural Role
------------------
The Council is responsible for:
1.  **Orchestration**: Receiving raw game events from the Engine.
2.  **Contextualization**: Enhancing raw events with Lore (RAG) and Game State.
3.  **Deliberation**: Using a "Committee" of agents (Director, Historian, Editor) to generate narrative.
4.  **Synchronization**: Managing the async/sync boundary between Python game loops and AgentScope.

Key Classes
-----------
- `NarrativeCouncil`: The main controller class.

Usage
-----
>>> council = NarrativeCouncil(game_state)
>>> narrative = council.deliberate("attack", {"target": "Mummy", "damage": 15})
>>> print(narrative)
"You swing your torch wildly, striking the dry linen of the Mummy..."
"""

from typing import List, Dict, Any, Optional, Union
import random
import asyncio
import inspect
import logging

# Framework Imports
import framework.lore as lore_db 
from agentscope.message import Msg

# Configure Logging
logger = logging.getLogger(__name__)

class NarrativeCouncil:
    """
    The orchestrator of the narrative generation process.
    
    Attributes:
        game_state (GameState): Reference to the deterministic game state.
        director (AgentBase): The primary AgentScope agent responsible for drafting narrative.
    """
    
    def __init__(self, game_state: "GameState", director_agent=None):
        """
        Initialize the Council.
        
        Args:
            game_state: The "Hard Engine" state object.
            director_agent: An initialized AgentScope agent (The Director).
        """
        self.game_state = game_state
        self.director = director_agent
        # logger.info("Narrative Council initialized.")
        
    def set_director(self, director_agent):
        """Updates the director agent instance dynamically."""
        self.director = director_agent
        
    # =========================================================================
    # SECTION: Retrieval Augmented Generation (RAG)
    # =========================================================================
    
    def retrieve_context(self, query: str) -> str:
        """
        Retrieves relevant lore using the LoreManager (RAG).
        
        The Historian role is automated here. We query the static database
        to find flavor text, rules, or atmosphere descriptions relevant to the
        current event.
        
        Args:
            query (str): The search term (e.g., "Crypt Atmosphere").
            
        Returns:
            str: A formatted string of retrieved lore snippets.
        """
        if not hasattr(lore_db, "LORE_MANAGER") or not lore_db.LORE_MANAGER:
            # logger.warning("LoreManager not initialized. Returning empty context.")
            return ""

        entries = lore_db.LORE_MANAGER.retrieve(query)
        if not entries:
            return ""
            
        # Format the retrieved entries for the LLM context window
        context_str = "\n\n".join([f"[{e.title}]: {e.content}" for e in entries])
        return context_str

    # =========================================================================
    # SECTION: Main Deliberation Loop
    # =========================================================================

    def deliberate(self, event_type: str, context: Dict[str, Any]) -> str:
        """
        Conducts a council meeting to generate narrative text.
        
        This is the main entry point for the Game Engine. It handles the full pipeline:
        1. Context Gathering (State + Lore)
        2. Agent Execution (LLM or Rule-Based Fallback)
        3. Result Formatting
        
        Args:
            event_type (str): The type of event (e.g., "move", "attack", "perceive").
            context (Dict): Key-value pairs describing the event details.
            
        Returns:
            str: The final narrative description.
        """
        # 1. Gather Context (Retrieval Augmented Generation)
        # We extract key entities to query the Lore Database
        active_char = context.get("character", None)
        pos = context.get("pos", (0,0))
        direction = context.get("direction", "")
        
        # Construct a search query for the Lore DB
        query = f"{event_type} {direction}"
        if active_char:
            query += f" {active_char.name} {active_char.char_class}"
            
        lore_context = self.retrieve_context(query)
        
        # 2. Committee Execution
        # If we have a Director Agent (LLM), we use it. Otherwise, we fallback to templates.
        if self.director:
            return self._deliberate_llm(event_type, context, active_char, lore_context)
        else:
            # The "Rule-Based" pipeline simulates the 3-step agent process deterministically
            proposal = self._propose_rule_based(event_type, context, active_char, lore_context)
            critique = self._critique_rule_based(proposal, active_char, lore_context)
            return self._judge_rule_based(proposal, critique)

    # =========================================================================
    # SECTION: LLM Integration (The Soft Engine)
    # =========================================================================

    def _deliberate_llm(self, event_type: str, context: Dict[str, Any], character: Any, lore: str) -> str:
        """
        Uses the Director Agent to simulate the full committee process via LLM.
        
        Constructs a prompt that embodies the Proposer-Critic-Judge workflow
        and sends it to the AgentScope agent.
        
        Handles the Async/Sync bridge if the agent is asynchronous.
        """
        # Formulate the Character Context
        char_info = f"{character.name} ({character.char_class})" if character else "The Party"
        if character and hasattr(character, "personality"):
             char_info += f", Personality: {", ".join(character.personality)}"
            
        # Formulate the Mega-Prompt
        # This prompt instructs the single model to act as the entire committee
        prompt = f"""
COMMITTEE SESSION START
Event: {event_type.upper()}
Actor: {char_info}
Location: {context.get("pos")}
Action: {context.get("direction", "act")}

LORE CONTEXT:
{lore}

TASK:
1. PROPOSER: Draft a short, atmospheric description of this action.
2. CRITIC: Check if it fits the "Scarab of Ra" tone (Scientific Horror) and Character Persona.
3. EDITOR: Finalize the text. Output ONLY the final narrative.
"""
        msg = Msg(name="System", content=prompt, role="system")
        
        try:
            # ---------------------------------------------------------
            # The Async/Sync Bridge
            # ---------------------------------------------------------
            # Problem: AgentScope agents might be async, but our Game Engine is sync.
            # Solution: We inspect the agent reply method. If it is a coroutine,
            # we must run it in an event loop.
            
            if inspect.iscoroutinefunction(self.director.reply):
                # We are in sync context, but need to run async code.
                try:
                    loop = asyncio.get_event_loop()
                except RuntimeError:
                    # No loop exists in this thread, create a new one
                    loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(loop)
                
                if loop.is_running():
                    # CRITICAL: We cannot block a running loop.
                    # In a web context, we would await. In a sync CLI, this is tricky.
                    # We return a placeholder to avoid deadlocks.
                    return "The Council deliberates... (Async pending)"
                else:
                    # Run the coroutine until completion
                    response = loop.run_until_complete(self.director.reply(msg))
            else:
                # Synchronous agent (easy mode)
                response = self.director(msg)

            # Extract content from AgentScope Msg object
            if hasattr(response, "content"):
                return response.content
            return str(response)
            
        except Exception as e:
            return f"The Council is silent. (Error: {e})"

    # =========================================================================
    # SECTION: Rule-Based Fallback (The Safety Net)
    # =========================================================================

    def _propose_rule_based(self, event_type: str, context: Dict[str, Any], character: Any, lore: str) -> str:
        """
        Fallback logic: Templates.
        Used when the LLM is unavailable, too slow, or configured off.
        """
        base_text = ""
        if event_type == "move":
            direction = context.get("direction", "forward")
            base_text = f"The party cautiously advances {direction}."
            # Inject flavor based on Lore presence
            if "Obsidian Hall" in lore:
                base_text += " The walls shimmer like black glass."
            elif "Mirror Pool" in lore:
                base_text += " The air grows humid and metallic."
        elif event_type == "recruit":
            base_text = f"A new adventurer, {character.name}, steps out from the shadows."
        elif event_type == "idle":
             if character:
                personality = ", ".join(character.personality) if hasattr(character, "personality") else "stoic"
                base_text = f"{character.name} looks around, their {personality} nature making them uneasy."
             else:
                base_text = "The dungeon is silent."
        elif event_type == "cast":
             spell = context.get("spell", "magic")
             base_text = f"{character.name} chants arcane words, invoking {spell}!"
        else:
             base_text = f"{character.name if character else "The party"} performs {event_type}."

        return base_text

    def _critique_rule_based(self, proposal: str, character: Any, lore: str) -> str:
        """
        Fallback logic: Simple substring checks.
        Acts as a sanity check for the template system.
        """
        critiques = []
        if character:
            # alignment = character.alignment # Example check
            pass
        return " | ".join(critiques)

    def _judge_rule_based(self, proposal: str, critique: str) -> str:
        """
        Fallback logic: String replacement based on critiques.
        Finalizes the text.
        """
        final_text = proposal
        # Example fix: Ensure consistent tone
        if "ALIGNMENT_FIX" in critique:
            final_text = final_text.replace("making them uneasy", "grinning with malicious intent")
        return final_text

