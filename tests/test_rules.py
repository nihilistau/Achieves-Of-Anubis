import pytest
import asyncio
from unittest.mock import MagicMock, AsyncMock
from framework.rules_council import RulesCouncil
from agentscope.message import Msg

@pytest.mark.asyncio
async def test_rules_adjudicate():
    # Mock config
    config = {"model_name": "mock"}
    
    # Mock OpenAIChatModel inside agents
    with pytest.MonkeyPatch.context() as m:
        m.setattr("agents.rules_agents.OpenAIChatModel", MagicMock())
        
        # Initialize
        council = RulesCouncil(config)
        
        # Inject Mock Response for Expert (Needs to be AsyncMock)
        expert_mock = AsyncMock()
        expert_mock.return_value = Msg(name="Expert", content="Fire burns wood.", role="assistant")
        council.expert.reply = expert_mock
        
        # Inject Mock Response for Arbiter (Needs to be AsyncMock)
        arbiter_mock = AsyncMock()
        arbiter_mock.return_value = Msg(name="Arbiter", content='```json\n{"success": true, "damage": 10, "description": "It burns."}\n```', role="assistant")
        council.arbiter.reply = arbiter_mock
        
        # Test private async method directly since adjudicate() does loop magic
        result = await council._adjudicate_async("Burn wood", {})
        
        assert result["success"] is True
        assert result["damage"] == 10
        assert "burns" in result["description"]
