import pytest
import asyncio
from unittest.mock import MagicMock, AsyncMock

from game.scarab_engine import GameState
from framework.council import ScarabCouncil
from agents.council_agents import ProposerAgent, CriticAgent, JudgeAgent
from agentscope.message import Msg

# Mock Agentscope AgentBase
class MockAgent:
    def __init__(self, name):
        self.name = name
    async def reply(self, x):
        return Msg(name=self.name, content=f"Response from {self.name}", role="assistant")

@pytest.fixture
def mock_config():
    return {
        "model_name": "mock-model",
        "api_key": "mock",
        "api_base": "http://localhost:9999/v1"
    }

@pytest.fixture
def mock_game_state():
    return GameState()

def test_council_init_legacy(mock_game_state):
    director = MockAgent("Director")
    council = ScarabCouncil(mock_game_state, director_agent=director)
    assert council.director == director
    assert council.proposer is None

def test_council_init_multi_agent(mock_game_state, mock_config):
    # Mock OpenAIChatModel inside agents
    with pytest.MonkeyPatch.context() as m:
        m.setattr("agents.council_agents.OpenAIChatModel", MagicMock())
        
        council = ScarabCouncil(
            mock_game_state, 
            model_config=mock_config, 
            lore_path="dummy_lore.txt"
        )
        
        assert council.proposer is not None
        assert council.critic is not None
        assert council.judge is not None
        assert isinstance(council.proposer, ProposerAgent)

def test_deliberate_fallback(mock_game_state):
    council = ScarabCouncil(mock_game_state)
    # Should use rule-based fallback
    res = council.deliberate("move", {"direction": "north"})
    assert "north" in res  # Phase-sensitive templates mention direction

@pytest.mark.asyncio
async def test_deliberate_multi_agent_flow(mock_game_state):
    # Setup Council with Mocks
    council = ScarabCouncil(mock_game_state)
    council.proposer = AsyncMock()
    council.proposer.reply.return_value = Msg(name="Proposer", content="Option 1\nOption 2", role="assistant")

    council.critic = AsyncMock()
    council.critic.reply.return_value = Msg(name="Critic", content="Critique: Option 1 is better", role="assistant")

    council.judge = AsyncMock()
    council.judge.reply.return_value = Msg(name="Judge", content="Final Narrative: You walk north.", role="assistant")

    # deliberate() now properly bridges sync→async and returns the result
    result = council.deliberate("move", {"direction": "north"})

    # Verify we got the actual narrative back (not a placeholder)
    assert "You walk north" in result

    # Verify all agents were called
    council.proposer.reply.assert_called_once()
    council.critic.reply.assert_called_once()
    council.judge.reply.assert_called_once()
