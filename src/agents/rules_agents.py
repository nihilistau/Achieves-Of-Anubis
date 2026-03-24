import sys
from agentscope.agent import AgentBase
from agentscope.message import Msg
from agentscope.model import OpenAIChatModel

class RuleExpertAgent(AgentBase):
    """
    Expert on game mechanics and interactions.
    """
    def __init__(self, name: str, model_config: dict):
        super().__init__()
        self.name = name
        self.sys_prompt = """
You are the Rule Expert for the roguelike game 'Scarab of Ra'.
Your knowledge base includes:
- D&D 5e style mechanics (Attributes, Saving Throws).
- Elemental interactions (Fire burns wood, Sand abrades flesh).
- Status effects (Blind, Poison, Stun).

When presented with an action, explain the relevant mechanics.
Do NOT decide the outcome, just cite the "laws of physics/magic".
"""
        self.model = OpenAIChatModel(
            model_name=model_config.get("model_name", "local-model"),
            api_key=model_config.get("api_key", "lm-studio"),
            client_kwargs={"base_url": model_config.get("api_base", "http://localhost:1234/v1")},
            generate_kwargs=model_config.get("generate_args", {})
        )

    async def reply(self, x: Msg = None) -> Msg:
        prompt = f"""
{self.sys_prompt}

Action: {x.content}

Explain the mechanics involved.
"""
        messages = [{"role": "user", "content": prompt}]
        try:
            res = self.model(messages)
            content = res.text if hasattr(res, "text") else str(res)
        except Exception as e:
            content = f"Rule lookup failed: {e}"
        return Msg(name=self.name, content=content, role="assistant")


class ArbiterAgent(AgentBase):
    """
    Decides the outcome of an action based on rules.
    """
    def __init__(self, name: str, model_config: dict):
        super().__init__()
        self.name = name
        self.sys_prompt = """
You are the Arbiter. You decide the outcome of game actions based on the provided rules.
Output must be a JSON object with:
- success: boolean
- damage: integer (0 if none)
- effects: list of strings (e.g. ["stunned", "wet"])
- description: short summary of the mechanical result
"""
        self.model = OpenAIChatModel(
            model_name=model_config.get("model_name", "local-model"),
            api_key=model_config.get("api_key", "lm-studio"),
            client_kwargs={"base_url": model_config.get("api_base", "http://localhost:1234/v1")},
            generate_kwargs=model_config.get("generate_args", {})
        )

    async def reply(self, x: Msg = None) -> Msg:
        # Input expected: Action + Expert Analysis
        prompt = f"""
{self.sys_prompt}

Context:
{x.content}

Decide the outcome. JSON ONLY.
"""
        messages = [{"role": "user", "content": prompt}]
        try:
            res = self.model(messages)
            content = res.text if hasattr(res, "text") else str(res)
        except Exception as e:
            content = "{ \"success\": false, \"error\": \"" + str(e) + "\" }"
        return Msg(name=self.name, content=content, role="assistant")
