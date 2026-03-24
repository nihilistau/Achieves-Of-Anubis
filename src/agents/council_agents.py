import sys
import os
from typing import Optional, List, Dict, Any

from agentscope.agent import AgentBase
from agentscope.message import Msg
from agentscope.model import OpenAIChatModel

import asyncio

class CouncilAgentBase(AgentBase):
    """
    Base class for Council agents (Proposer, Critic, Judge).
    """
    def __init__(self, name: str, model_config: dict, sys_prompt: str):
        super().__init__()
        self.name = name
        self.sys_prompt = sys_prompt
        self.model = OpenAIChatModel(
            model_name=model_config.get("model_name", "local-model"),
            api_key=model_config.get("api_key", "lm-studio"),
            client_kwargs={"base_url": model_config.get("api_base", "http://localhost:1234/v1")},
            generate_kwargs=model_config.get("generate_args", {})
        )

    async def _call_model(self, prompt: str) -> str:
        messages = [
            {"role": "system", "content": self.sys_prompt},
            {"role": "user", "content": prompt}
        ]
        try:
            res = self.model(messages)
            if asyncio.iscoroutine(res):
                res = await res
            content = res.text if hasattr(res, "text") else str(res)
        except Exception as e:
            content = f"Error in {self.name}: {e}"
        return content

class ProposerAgent(CouncilAgentBase):
    """
    Generates narrative options for an event.
    """
    def __init__(self, name: str, model_config: dict):
        sys_prompt = """
You are the Proposer in the Narrative Council for 'Scarab of Ra'.
Your role is to generate 2 distinct narrative options for the given game event.
Style: Scientific Horror, early 20th-century archaeology.
Output format:
Option 1: [Text]
Option 2: [Text]
"""
        super().__init__(name, model_config, sys_prompt)

    async def reply(self, x: Msg = None) -> Msg:
        event_context = x.content
        prompt = f"""
Event Context:
{event_context}

Generate 2 distinct narrative descriptions for this event.
One should be direct and action-oriented.
The other should be atmospheric and ominous.
"""
        content = await self._call_model(prompt)
        return Msg(name=self.name, content=content, role="assistant")

class CriticAgent(CouncilAgentBase):
    """
    Critiques narrative options based on Lore and Tone.
    """
    def __init__(self, name: str, model_config: dict, lore_path: str):
        sys_prompt = """
You are the Critic in the Narrative Council for 'Scarab of Ra'.
Your role is to review narrative options and check for consistency with Lore and Tone.
Tone: Scientific Horror (Lovecraft meets Indiana Jones).
"""
        super().__init__(name, model_config, sys_prompt)
        self.lore = self._load_lore(lore_path)

    def _load_lore(self, path: str) -> str:
        if not os.path.exists(path):
            return ""
        try:
            with open(path, "r", encoding="utf-8") as f:
                return f.read()
        except Exception:
            return ""

    async def reply(self, x: Msg = None) -> Msg:
        # Expected input: "Context: ... \n Options: ..."
        input_text = x.content
        prompt = f"""
Relevant Lore:
{self.lore[:1000]}

{input_text}

Task:
Critique the options. Identify which one fits the tone best.
Point out any contradictions with the lore.
"""
        content = await self._call_model(prompt)
        return Msg(name=self.name, content=content, role="assistant")

class JudgeAgent(CouncilAgentBase):
    """
    Selects and refines the final narrative.
    """
    def __init__(self, name: str, model_config: dict):
        sys_prompt = """
You are the Judge in the Narrative Council for 'Scarab of Ra'.
Your role is to select the best narrative option and refine it into a final output.

QUALITY CHECKLIST (you must mentally verify each before outputting):
1. TONE: Scientific Horror — clinical observation cracking under supernatural pressure.
   Measurements, materials, architectural terms that slip into wrongness.
2. LORE ACCURACY: No invented game stats, items, or locations. Use only what's provided.
3. ATMOSPHERE: Must evoke dread, mystery, or tension. Never generic fantasy.
4. LENGTH: 20-80 words. Concise and punchy. No padding.
5. ACTION CLARITY: The mechanical outcome (moved, took damage, found item) must be clear.
6. CHARACTER VOICE: If a character is acting, reflect their personality.

The output must be a single paragraph. No meta-commentary. No options. Just the final narrative.
"""
        super().__init__(name, model_config, sys_prompt)

    async def reply(self, x: Msg = None) -> Msg:
        # Expected input: "Options: ... \n Critique: ..."
        input_text = x.content
        prompt = f"""
{input_text}

Task:
Select the best option based on the critique.
Edit it to be more impactful.
Output ONLY the final narrative text.
"""
        content = await self._call_model(prompt)
        return Msg(name=self.name, content=content, role="assistant")
