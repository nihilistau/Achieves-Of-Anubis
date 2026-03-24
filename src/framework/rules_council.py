import json
import logging
import asyncio
from agents.rules_agents import RuleExpertAgent, ArbiterAgent
from agentscope.message import Msg
from framework.agent_logger import GLOBAL_LOG

logger = logging.getLogger(__name__)

class RulesCouncil:
    """
    Orchestrates the adjudication of complex game actions.
    """
    def __init__(self, model_config: dict):
        self.expert = RuleExpertAgent("RuleExpert", model_config)
        self.arbiter = ArbiterAgent("Arbiter", model_config)

    def adjudicate(self, action: str, context: dict) -> dict:
        """
        Determines the outcome of a complex action.
        
        Args:
            action (str): The player's intent (e.g. "I throw oil on the fire")
            context (dict): Relevant game state (target stats, player stats)
            
        Returns:
            dict: The mechanical outcome (damage, status effects, etc.)
        """
        # Run async workflow synchronously if needed
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                # If we are in an event loop (e.g. FastAPI), we can't block.
                # But the game engine expects a sync return.
                # For this prototype, we'll return a placeholder or try to handle it.
                # Ideally, the engine should be async.
                # For now, let's create a task and return a pending result (safe failure)
                # Or simply log error.
                return {"success": False, "description": "Rules Council pending (Async limitation)."}
            else:
                return loop.run_until_complete(self._adjudicate_async(action, context))
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            return loop.run_until_complete(self._adjudicate_async(action, context))

    async def adjudicate_async(self, action: str, context: dict) -> dict:
        """Async version of adjudication."""
        return await self._adjudicate_async(action, context)

    async def _adjudicate_async(self, action: str, context: dict) -> dict:
        GLOBAL_LOG.log("RulesCouncil", f"Adjudicating: {action}", {"context": context})
        
        # 1. Expert Analysis
        context_str = json.dumps(context, default=str)
        expert_query = f"Action: {action}\nContext: {context_str}"
        expert_msg = await self.expert.reply(Msg(name="System", content=expert_query, role="system"))
        
        GLOBAL_LOG.log("RuleExpert", f"Analyzed: {expert_msg.content[:50]}...", {"full_text": expert_msg.content})

        # 2. Arbiter Decision
        arbiter_query = f"Action: {action}\nRules Analysis: {expert_msg.content}\nContext: {context_str}"
        arbiter_msg = await self.arbiter.reply(Msg(name="System", content=arbiter_query, role="system"))
        
        GLOBAL_LOG.log("Arbiter", f"Ruled: {arbiter_msg.content[:50]}...", {"full_text": arbiter_msg.content})
        
        # 3. Parse JSON
        try:
            # Attempt to extract JSON from code block if present
            content = arbiter_msg.content
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0].strip()
            elif "```" in content:
                content = content.split("```")[0].strip()
                
            return json.loads(content)
        except Exception as e:
            logger.error(f"Failed to parse Arbiter output: {e}")
            return {"success": False, "description": f"The action had no effect (Arbiter Error: {e})."}
