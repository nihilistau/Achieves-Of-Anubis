"""
Director Agent
==============

The Director Agent is responsible for the "Narrative Layer" of the game.
While the Engine handles the math (hit points, positions), the Director handles the *feeling*.

Roles:
1.  **Atmosphere**: Adjusting description based on "Tension" levels.
2.  **Lore Injection**: Weaving static lore files into dynamic event descriptions.
3.  **Consistency**: Ensuring the tone remains "Scientific Horror".

Architecture:
- Inherits from `agentscope.agent.AgentBase`.
- Uses `OpenAIChatModel` to interface with local LLMs (LM Studio/Ollama) or OpenAI.
"""

import sys
import os
import json
from typing import Optional, List, Dict, Any

from agentscope.agent import AgentBase
from agentscope.message import Msg
from agentscope.model import OpenAIChatModel

class DirectorAgent(AgentBase):
    """
    The Director Agent orchestrates the storytelling experience.
    
    Attributes:
        name (str): Agent identifier.
        lore (str): Loaded text content of the game's lore bible.
        tension (int): 0-100 scale representing narrative pacing.
        turn_count (int): Track game duration for pacing curves.
    """
    
    def __init__(self, name: str, model_config: dict, lore_path: str, sys_prompt: str = None):
        super().__init__()
        self.name = name
        self.lore_path = lore_path
        self.lore = self._load_lore(lore_path)
        self.tension = 10  # Starts low (Exploration phase)
        self.turn_count = 0
        
        # Initialize Model (using OpenAIChatModel as standard interface)
        # Allows swapping between GPT-4 and Local Llama models via config
        self.model = OpenAIChatModel(
            model_name=model_config.get("model_name", "local-model"),
            api_key=model_config.get("api_key", "lm-studio"),
            client_kwargs={"base_url": model_config.get("api_base", "http://localhost:1234/v1")},
            generate_kwargs=model_config.get("generate_args", {})
        )
        
        if sys_prompt:
             self.sys_prompt = sys_prompt + "\nCurrent Tension Level: {tension}/100."
        else:
             self.sys_prompt = """
You are the Director for the roguelike game 'Scarab of Ra'.
Your role is to narrate the player's actions with atmospheric, consistent prose.
The tone should be: Scientific, slightly detached but foreboding, early 20th-century archaeology style.
Use the provided Lore to add depth. Do NOT invent game mechanics, only describe what happens.
Current Tension Level: {tension}/100.
"""

    def _load_lore(self, path: str) -> str:
        """Loads the static lore file to ground the agent's hallucinations."""
        if not os.path.exists(path):
            return "The ancient pyramid is silent. (Lore file missing)"
        try:
            with open(path, "r", encoding="utf-8") as f:
                return f.read()
        except Exception as e:
            return f"Error loading lore: {e}"

    async def reply(self, x: Msg = None) -> Msg:
        """
        Process a game event and return a narrative description.
        
        Args:
            x (Msg): The input message containing the raw event (e.g., "Player moved North").
            
        Returns:
            Msg: The narrative response (e.g., "Dust motes dance as you step North...").
        """
        event_description = x.content
        self.turn_count += 1
        
        # Dynamic Pacing Logic
        # Combat spikes tension; Walking lowers it slowly.
        if "COMBAT" in event_description or "Enemy" in event_description:
            self.tension = min(self.tension + 20, 100)
        else:
            self.tension = max(self.tension - 5, 10)
            
        # Construct Dynamic Prompt
        prompt = f"""
{self.sys_prompt.format(tension=self.tension)}

### Relevant Lore Excerpt
{self.lore[:2000]}

### The Event
{event_description}

### Task
Write a 1-3 sentence description of this event.
If Tension is high (>70), make it urgent and terrifying.
If Tension is low (<30), focus on the eerie silence and dust.
"""
        messages = [
            {"role": "system", "content": self.sys_prompt.format(tension=self.tension)},
            {"role": "user", "content": prompt}
        ]
        
        try:
            res = self.model(messages)
            content = res.text if hasattr(res, "text") else str(res)
        except Exception as e:
            content = f"The shadows deepen. (Director offline: {e})"
            
        return Msg(name=self.name, content=content, role="assistant")

