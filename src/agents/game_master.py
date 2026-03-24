import sys
import os
import asyncio
from typing import Optional

from agentscope.agent import AgentBase
from agentscope.message import Msg
from agentscope.model import OpenAIChatModel
from framework.lore import LORE_MANAGER
from framework.agent_logger import GLOBAL_LOG

class GameMasterAgent(AgentBase):
    """
    The central agent for "Scarab of Ra".
    Capabilities:
    1. Interprets user intent (Game Action vs. Conversation).
    2. Executes game logic via the Engine.
    3. Uses RAG to answer lore questions.
    """
    def __init__(self, name: str, model_config: dict, game_engine, lore_path: str, director_agent=None):
        super().__init__()
        self.name = name
        self.game = game_engine
        self.lore_path = lore_path
        self.director = director_agent
        
        # Initialize Model
        # We handle the model init here to keep it encapsulated
        self.model = OpenAIChatModel(
            model_name=model_config["model_name"],
            api_key=model_config["api_key"],
            client_kwargs={"base_url": model_config["api_base"]},
            generate_kwargs=model_config["generate_args"]
        )
        self.sys_prompt = "You are the Game Master for Scarab of Ra. Manage the game state and narrate the adventure."

    async def reply(self, x: Msg = None) -> Msg:
        user_input = x.content.lower().strip()
        
        # 1. Direct Game Command (Heuristic)
        # If it matches a move command exactly, bypass LLM for speed
        if user_input.startswith("move ") or user_input in ["north", "south", "east", "west", "look"]:
            if user_input in ["north", "south", "east", "west"]:
                user_input = f"move {user_input}"
            
            # The Engine process_action method now calls the NarrativeCouncil internally.
            # So the result string IS the narrative description.
            if hasattr(self.game, "process_action_async") and asyncio.iscoroutinefunction(self.game.process_action_async):
                 result = await self.game.process_action_async(user_input)
            else:
                 result = self.game.process_action(user_input)
            
            GLOBAL_LOG.log(self.name, f"Processed direct command: {user_input}", {"result": result[:50]})
            return Msg(name=self.name, content=result, role="assistant")
        
        # 2. LLM / RAG Processing
        GLOBAL_LOG.log(self.name, f"Consulting Lore/LLM for: {user_input}")
        
        # Retrieve relevant lore using the Lore Manager (Vector Search)
        lore_entries = LORE_MANAGER.retrieve(user_input, limit=3)
        lore_context = "\n\n".join([f"[{e.title}]: {e.content}" for e in lore_entries])
        
        # Context Stuffing
        game_state_str = str(self.game.state.to_dict())
        
        prompt = f"""
{self.sys_prompt}

### Current Game State
{game_state_str}

### Relevant Lore
{lore_context}

### User Input
{x.content}

Instructions:
- If the user is asking about the story, use the Lore.
- If the user wants to perform a complex action (e.g. "throw oil at mummy"), describe the outcome based on rules.
- Keep responses concise.
"""
        messages = [
            {"role": "system", "content": self.sys_prompt},
            {"role": "user", "content": prompt}
        ]
        
        try:
            # Note: AgentScope models are often synchronous but wrapped
            # Check if we need await
            res = self.model(messages)
            if asyncio.iscoroutine(res):
                 res = await res
                 
            content = res.text if hasattr(res, "text") else str(res)
            
            GLOBAL_LOG.log(self.name, f"Responded: {content[:100]}...")
        except Exception as e:
            content = f"The spirits are silent (LLM Error: {e}). But the game continues."
            GLOBAL_LOG.log(self.name, f"Error: {e}")
            
        return Msg(name=self.name, content=content, role="assistant")

