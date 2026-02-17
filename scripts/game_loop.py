import sys
import os
import asyncio

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

import agentscope
from agentscope.agent import AgentBase, UserAgent
from agentscope.message import Msg
from agentscope.model import OpenAIChatModel

from game.scarab_engine import ScarabOfRaGame

# Configuration for LM Studio (Beast)
model_config = {
    "config_name": "local_llm",
    "model_type": "openai_chat",
    "api_base": "http://192.168.8.150:1234/v1",
    "api_key": "YOUR_API_KEY",
    "model_name": "qwen/qwen3-vl-8b",
    "generate_args": {
        "temperature": 0.7
    }
}

class GameMasterAgent(AgentBase):
    def __init__(self, name, model, sys_prompt):
        super().__init__()
        self.name = name
        self.model = model
        self.sys_prompt = sys_prompt
        self.game = ScarabOfRaGame()
        
    async def reply(self, x: Msg = None) -> Msg:
        # 1. Parse user intent using LLM (optional, or just regex for now)
        # For prototype, we pass the raw command to game engine if it starts with "move"
        # Otherwise we ask LLM to interpret.
        
        user_input = x.content.lower()
        
        game_response = ""
        
        if user_input.startswith("move"):
            game_response = self.game.process_action(user_input)
        elif user_input in ["north", "south", "east", "west"]:
             game_response = self.game.process_action(f"move {user_input}")
        else:
             # Let LLM handle narrative or other commands
             messages = [
                {"role": "system", "content": self.sys_prompt},
                {"role": "user", "content": f"Game Context: {json.dumps(self.game.state.to_dict())}\nUser Action: {x.content}"}
            ]
             res = self.model(messages)
             if asyncio.iscoroutine(res):
                res = await res
             content = res.text if hasattr(res, 'text') else str(res)
             return Msg(name=self.name, content=content, role="assistant")

        # Return game state update
        return Msg(name=self.name, content=f"Game Update: {game_response}", role="assistant")

import json

async def async_main():
    print("Initializing AgentScope Game Loop...")
    try:
        agentscope.init(project="RaConstruct", name="GameLoop", logging_level="INFO")
    except Exception as e:
        print(f"Init warning: {e}")

    # Setup Model
    model = OpenAIChatModel(
        model_name=model_config["model_name"],
        api_key=model_config["api_key"],
        client_kwargs={
            "base_url": model_config["api_base"]
        },
        generate_kwargs=model_config["generate_args"]
    )

    # Agents
    gm = GameMasterAgent(
        name="GameMaster",
        model=model,
        sys_prompt="You are the Game Master for Scarab of Ra. Interpret user actions into game commands (move north/south/east/west) or describe the environment."
    )
    
    user = UserAgent(name="Player")
    
    # Simple Loop
    msg = Msg(name="System", content="Welcome to Scarab of Ra. The game begins.", role="system")
    print(msg.content)
    
    while True:
        # Get input from user (console for now)
        user_input = input("Player: ")
        if user_input == "exit": break
        
        msg = Msg(name="Player", content=user_input, role="user")
        response = await gm(msg)
        
        print(f"GM: {response.content}")

def main():
    asyncio.run(async_main())

if __name__ == "__main__":
    main()
