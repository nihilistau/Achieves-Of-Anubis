"""
Evaluator Agent
===============
Scores narrative output from the Judge against a structured rubric.
This is the quality gate that allows the system to self-monitor,
log benchmarks, and flag poor output for future fine-tuning.

Output: JSON scorecard logged to the `agent_events` SQLite table.
"""

import asyncio
import json
from agentscope.agent import AgentBase
from agentscope.message import Msg
from agentscope.model import OpenAIChatModel


SCORECARD_SCHEMA = """
Return ONLY a valid JSON object with this exact schema:
{
  "tone_match": <float 0.0-1.0>,      // How well does it match 'Scientific Horror' tone?
  "lore_accuracy": <float 0.0-1.0>,   // Are game facts accurate (no invented stats)?
  "length_ok": <bool>,                 // Is output between 20-150 words?
  "atmosphere": <float 0.0-1.0>,       // Does it evoke dread, mystery, or tension?
  "action_clarity": <float 0.0-1.0>,  // Is the mechanical outcome clearly communicated?
  "overall": <float 0.0-1.0>,         // Weighted composite score
  "flag": <bool>,                      // Should this output be flagged for review?
  "notes": <string>                    // One-line critique for the benchmark log
}
"""


class EvaluatorAgent(AgentBase):
    """
    Quality Evaluator for the Narrative Council pipeline.
    
    Placed after the Judge to score the final output against a rubric.
    Scores are logged to agent_events for benchmarking and trend analysis.
    """

    def __init__(self, name: str, model_config: dict):
        super().__init__()
        self.name = name
        self.model = OpenAIChatModel(
            model_name=model_config.get("model_name", "local-model"),
            api_key=model_config.get("api_key", "lm-studio"),
            client_kwargs={"base_url": model_config.get("api_base", "http://localhost:1234/v1")},
            # Lower temperature for strict adherence to JSON schema
            generate_kwargs={**model_config.get("generate_args", {}), "temperature": 0.1}
        )
        self.sys_prompt = (
            "You are the Evaluator for the Scarab of Ra Narrative Council. "
            "Your job is to score narrative text against a strict rubric. "
            "You are NOT creative — you are analytical and precise. "
            f"{SCORECARD_SCHEMA}"
        )

    async def evaluate(self, narrative: str, game_context: dict) -> dict:
        """
        Score a narrative string against the rubric.
        
        Args:
            narrative: The Judge's final narrative output.
            game_context: Raw game state dict (event type, player pos, enemies, etc.)
        
        Returns:
            Scorecard dict.
        """
        prompt = (
            f"Game Context:\n{json.dumps(game_context, indent=2)}\n\n"
            f"Narrative to Score:\n\"{narrative}\"\n\n"
            "Evaluate the narrative against the rubric. Return ONLY the JSON scorecard."
        )
        messages = [
            {"role": "system", "content": self.sys_prompt},
            {"role": "user", "content": prompt}
        ]
        try:
            res = self.model(messages)
            if asyncio.iscoroutine(res):
                res = await res
            text = res.text if hasattr(res, "text") else str(res)
            # Strip any markdown fences if the model wraps in ```json
            text = text.strip().strip("```json").strip("```").strip()
            scorecard = json.loads(text)
        except json.JSONDecodeError:
            # Fallback scorecard when JSON parsing fails
            scorecard = {
                "tone_match": 0.5, "lore_accuracy": 0.5, "length_ok": True,
                "atmosphere": 0.5, "action_clarity": 0.5, "overall": 0.5,
                "flag": True, "notes": "Evaluator parse failure — raw output logged."
            }
        except Exception as e:
            scorecard = {
                "tone_match": 0.0, "lore_accuracy": 0.0, "length_ok": False,
                "atmosphere": 0.0, "action_clarity": 0.0, "overall": 0.0,
                "flag": True, "notes": f"Evaluator error: {e}"
            }
        return scorecard

    async def reply(self, x: Msg = None) -> Msg:
        """AgentScope-compatible reply interface."""
        content = x.content if x else {}
        narrative = content.get("narrative", "") if isinstance(content, dict) else str(content)
        game_context = content.get("context", {}) if isinstance(content, dict) else {}
        scorecard = await self.evaluate(narrative, game_context)
        return Msg(name=self.name, content=scorecard, role="assistant")
