"""
Narrative Council (Framework Component)
=======================================

The abstract orchestrator that coordinates the "Soft Engine" (Agents).
"""
from abc import ABC, abstractmethod
from typing import Dict, Any, List

class NarrativeCouncil(ABC):
    """
    A template for creating game-specific Narrative Councils.
    Subclass this for 'Scarab Council', 'Space Council', etc.
    """
    
    @abstractmethod
    def deliberate(self, event_type: str, context: Dict[str, Any]) -> str:
        """
        Orchestrate the conversation between agents (Proposer, Critic, Judge).
        """
        pass

# The code below was moved from `scara_council.py`

from typing import Optional, Union
import random
import asyncio
import concurrent.futures
import inspect
import logging

# Framework Imports
import framework.lore as lore_db 
from agentscope.message import Msg
from agents.council_agents import ProposerAgent, CriticAgent, JudgeAgent
from agents.evaluator_agent import EvaluatorAgent
from framework.agent_logger import GLOBAL_LOG
from framework.session_store import log_agent_event

# Configure Logging
logger = logging.getLogger(__name__)

class ScarabCouncil(NarrativeCouncil):
    """
    The orchestrator of the narrative generation process for Scarab of Ra.
    """
    
    def __init__(self, game_state: "GameState", director_agent=None, model_config=None, lore_path=None):
        """
        Initialize the Council.
        
        Args:
            game_state: The "Hard Engine" state object.
            director_agent: Legacy single-agent director.
            model_config: Configuration for multi-agent system.
            lore_path: Path to lore file for Critic agent.
        """
        self.game_state = game_state
        self.director = director_agent
        
        # Initialize Multi-Agent Committee if config is present
        self.proposer = None
        self.critic = None
        self.judge = None
        self.evaluator = None
        
        if model_config and lore_path:
            try:
                self.proposer = ProposerAgent("Proposer", model_config)
                self.critic = CriticAgent("Critic", model_config, lore_path)
                self.judge = JudgeAgent("Judge", model_config)
                self.evaluator = EvaluatorAgent("Evaluator", model_config)
            except Exception as e:
                print(f"Failed to initialize Council Agents: {e}")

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
        # Priority: Multi-Agent > Single Director > Rule-Based
        
        if self.proposer and self.critic and self.judge:
            return self._deliberate_multi_agent(event_type, context, active_char, lore_context)
            
        if self.director:
            return self._deliberate_llm(event_type, context, active_char, lore_context)
        else:
            # The "Rule-Based" pipeline simulates the 3-step agent process deterministically
            proposal = self._propose_rule_based(event_type, context, active_char, lore_context)
            critique = self._critique_rule_based(proposal, active_char, lore_context)
            return self._judge_rule_based(proposal, critique)

    # =========================================================================
    # SECTION: Multi-Agent Integration
    # =========================================================================

    def _deliberate_multi_agent(self, event_type: str, context: Dict[str, Any], character: Any, lore: str) -> str:
        """
        Orchestrates the Proposer -> Critic -> Judge workflow.

        Uses a dedicated thread with its own event loop to bridge the
        sync engine call into the async agent pipeline, so results are
        always returned (never fire-and-forget).
        """
        # Formulate initial context
        char_info = f"{character.name} ({character.char_class})" if character else "The Party"
        if character and hasattr(character, "personality"):
             char_info += f", Personality: {', '.join(character.personality)}"

        curse_phase = context.get("curse_phase", 1)
        curse_name = context.get("curse_name", "Whispers")
        level_name = context.get("level_name", "the tomb")

        event_desc = f"""
Event: {event_type.upper()}
Actor: {char_info}
Status: {', '.join(character.status_effects) if character else 'None'}
Location: {level_name} — {context.get('pos')}
Curse Phase: {curse_phase} ({curse_name})
Action: {context.get('direction', 'act')}
Lore Context: {lore[:500]}...
"""
        msg = Msg(name="System", content=event_desc, role="system")

        # Retrieve lore context for all agents (B4)
        lore_snippet = lore[:800] if lore else ""

        async def _run_pipeline(refinement_notes: str = ""):
            """Run Proposer → Critic → Judge. Optionally with refinement context."""
            # 1. Proposer (with lore + optional refinement)
            proposer_context = event_desc
            if lore_snippet:
                proposer_context += f"\nRelevant Lore:\n{lore_snippet}\n"
            if refinement_notes:
                proposer_context += f"\nPrevious attempt was scored low. Evaluator feedback:\n{refinement_notes}\nPlease improve.\n"

            p_input = Msg(name="System", content=proposer_context, role="system")
            p_msg = await self.proposer.reply(p_input)
            GLOBAL_LOG.log("Proposer", f"Proposed: {p_msg.content[:50]}...", {"full_text": p_msg.content})

            # 2. Critic (already has lore via constructor, also gets inline lore)
            c_input = Msg(name="Proposer", content=f"Context: {event_desc}\nLore: {lore_snippet[:500]}\nOptions:\n{p_msg.content}", role="user")
            c_msg = await self.critic.reply(c_input)
            GLOBAL_LOG.log("Critic", f"Critique: {c_msg.content[:50]}...", {"full_text": c_msg.content})

            # 3. Judge (with lore for independent verification — B3/B4)
            j_input = Msg(name="Critic", content=f"Lore: {lore_snippet[:500]}\nOptions:\n{p_msg.content}\nCritique:\n{c_msg.content}", role="user")
            j_msg = await self.judge.reply(j_input)
            GLOBAL_LOG.log("Judge", f"Verdict: {j_msg.content[:50]}...", {"full_text": j_msg.content})

            return j_msg.content

        async def workflow():
            GLOBAL_LOG.log("NarrativeCouncil", f"Deliberating on {event_type} for {character.name if character else 'Party'}")

            narrative = await _run_pipeline()

            # Evaluator feedback loop (B2): retry once if score is low
            if self.evaluator:
                try:
                    eval_input = Msg(name="System", content={"narrative": narrative, "context": context}, role="system")
                    e_msg = await self.evaluator.reply(eval_input)
                    scorecard = e_msg.content if isinstance(e_msg.content, dict) else {}
                    log_agent_event(self.evaluator.name, "scorecard", "Narrative Evaluation Completed", scorecard)

                    overall = scorecard.get("overall", 1.0)
                    flagged = scorecard.get("flag", False)
                    notes = scorecard.get("notes", "")

                    if (overall < 0.6 or flagged) and notes:
                        GLOBAL_LOG.log("NarrativeCouncil", f"Score {overall:.2f} below threshold — retrying with feedback: {notes}")
                        narrative = await _run_pipeline(refinement_notes=notes)
                        # Re-evaluate the retry (log only, no further retries)
                        try:
                            e2_input = Msg(name="System", content={"narrative": narrative, "context": context}, role="system")
                            e2_msg = await self.evaluator.reply(e2_input)
                            log_agent_event(self.evaluator.name, "scorecard_retry", "Retry Evaluation", e2_msg.content)
                        except Exception:
                            pass
                except Exception as e:
                    logger.warning(f"Evaluator failed (non-fatal): {e}")

            return narrative

        return self._run_async_workflow(workflow, event_type, context, character, lore)

    def _run_async_workflow(self, workflow, event_type, context, character, lore):
        """
        Bridge sync→async: runs the workflow coroutine and returns the result.

        Strategy:
          - If no loop is running, use run_until_complete directly.
          - If inside a running loop (Uvicorn), spin up a worker thread
            with its own event loop so we can block and return the result.
          - On any failure, fall back to the rule-based pipeline.
        """
        try:
            try:
                loop = asyncio.get_running_loop()
            except RuntimeError:
                loop = None

            if loop is not None:
                # We're inside Uvicorn's event loop — run in a dedicated thread
                with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
                    future = pool.submit(asyncio.run, workflow())
                    return future.result(timeout=30)
            else:
                return asyncio.run(workflow())
        except Exception as e:
            logger.error(f"Council multi-agent failed, falling back to rule-based: {e}")
            proposal = self._propose_rule_based(event_type, context, character, lore)
            critique = self._critique_rule_based(proposal, character, lore)
            return self._judge_rule_based(proposal, critique)

    # =========================================================================
    # SECTION: LLM Integration (The Soft Engine)
    # =========================================================================

    def _deliberate_llm(self, event_type: str, context: Dict[str, Any], character: Any, lore: str) -> str:
        """
        Uses the Director Agent to simulate the full committee process via LLM.

        Constructs a prompt that embodies the Proposer-Critic-Judge workflow
        and sends it to the AgentScope agent.
        """
        # Formulate the Character Context
        char_info = f"{character.name} ({character.char_class})" if character else "The Party"
        if character and hasattr(character, "personality"):
             char_info += f", Personality: {', '.join(character.personality)}"

        prompt = f"""
COMMITTEE SESSION START
Event: {event_type.upper()}
Actor: {char_info}
Status: {', '.join(character.status_effects) if character else 'None'}
Location: {context.get('pos')}
Action: {context.get('direction', 'act')}

LORE CONTEXT:
{lore}

TASK:
1. PROPOSER: Draft a short, atmospheric description of this action.
2. CRITIC: Check if it fits the "Scarab of Ra" tone (Scientific Horror) and Character Persona.
3. EDITOR: Finalize the text. Output ONLY the final narrative.
"""
        msg = Msg(name="System", content=prompt, role="system")

        try:
            GLOBAL_LOG.log("Director", f"Directing narrative for {event_type}")
            response = self.director(msg)

            # If we get a coroutine back, resolve it properly
            if inspect.iscoroutine(response):
                async def _await_response():
                    return await response

                try:
                    loop = asyncio.get_running_loop()
                except RuntimeError:
                    loop = None

                if loop is not None:
                    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
                        future = pool.submit(asyncio.run, _await_response())
                        response = future.result(timeout=30)
                else:
                    response = asyncio.run(_await_response())

            # Extract content from AgentScope Msg object
            if hasattr(response, "content"):
                return response.content
            return str(response)

        except Exception as e:
            logger.error(f"Director LLM failed, falling back to rule-based: {e}")
            proposal = self._propose_rule_based(event_type, context, character, lore)
            critique = self._critique_rule_based(proposal, character, lore)
            return self._judge_rule_based(proposal, critique)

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
            curse_phase = context.get("curse_phase", 1)
            level_name = context.get("level_name", "the tomb")

            # Phase-sensitive movement templates
            if curse_phase == 1:
                templates = [
                    f"The party advances {direction} through {level_name}. Dust motes drift in the lantern light.",
                    f"Footsteps echo as the party moves {direction}. The hieroglyphs on the walls seem freshly carved.",
                    f"The party presses {direction}. A faint smell of natron and old incense hangs in the air.",
                    f"Moving {direction}, the party notes the compass needle trembling. The stonework here predates the Dynasty.",
                ]
            elif curse_phase == 2:
                templates = [
                    f"The party pushes {direction} through {level_name}. Something scrapes in the darkness behind them.",
                    f"They advance {direction}. The shadows in the corners are too dark, too still — watching.",
                    f"Moving {direction}, the lantern gutters. The corridor ahead was not this narrow a moment ago.",
                    f"The party forces themselves {direction}. Somewhere deep below, stone grinds against stone.",
                ]
            else:  # Phase 3
                templates = [
                    f"The party staggers {direction}. The walls pulse with a rhythm like a heartbeat. The tomb is awake.",
                    f"They push {direction} through air thick as water. The geometry is wrong — angles that should be right are not.",
                    f"Moving {direction}. Every passage feels like it leads inward now. The tomb is contracting.",
                    f"The party claws {direction}. The stone is warm. The hieroglyphs are screaming silently.",
                ]

            import random as _rng
            base_text = _rng.choice(templates)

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
             caster = character.name if character else "The party"
             base_text = f"{caster} chants arcane words, invoking {spell}!"
        else:
             base_text = f"{character.name if character else 'The party'} performs {event_type}."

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

