import agentscope
from agentscope.agent import AgentBase, UserAgent
from agentscope.message import Msg

# Configuration for LM Studio
# Assuming LM Studio is running on The Beast (192.168.8.180:1234)
# and mimics OpenAI API.
model_config = {
    "config_name": "local_llm",
    "model_type": "openai_chat",
    "api_base": "http://192.168.8.150:1234/v1",
    "api_key": "YOUR_API_KEY",  # LM Studio usually ignores this
    "model_name": "qwen/qwen3-vl-8b", # This might need to match the loaded model in LM Studio
    "generate_args": {
        "temperature": 0.7
    }
}

class SimpleAgent(AgentBase):
    def __init__(self, name, model, sys_prompt):
        super().__init__()
        self.name = name
        self.model = model
        self.sys_prompt = sys_prompt
        
    async def reply(self, x: Msg = None) -> Msg:
        # Prepend system prompt if it's the first turn or handle context
        # OpenAIChatModel expects a list of messages (dicts) or specialized format
        messages = [
            {"role": "system", "content": self.sys_prompt},
            {"role": "user", "content": x.content}
        ]
        res = self.model(messages)
        if asyncio.iscoroutine(res):
            res = await res
        
        # Check if response is a simple object or has attributes
        content = res.text if hasattr(res, 'text') else str(res)
        return Msg(name=self.name, content=content, role="assistant")

import asyncio

def main():
    asyncio.run(async_main())

async def async_main():
    print("Initializing AgentScope...")
    try:
        # Initialize AgentScope environment
        agentscope.init(project="RaConstruct", name="HelloTest", logging_level="DEBUG")
        
    except Exception as e:
        print(f"Failed to init AgentScope: {e}")
        return

    # Create Agents
    print("Creating agents...")

    from agentscope.model import OpenAIChatModel
    
    # Create a model instance
    # OpenAIChatModel expects specific args. 'api_base' might be the correct arg name for older/newer versions?
    # The warning said 'base_url' was unknown, so let's try 'api_base' or just pass it in **kwargs if supported
    # Warning said: Unknown keyword arguments: ['config_name', 'base_url', 'generate_args']
    # So 'api_key' and 'model_name' were accepted.
    # We need to find how to set the base url.
    
    model = OpenAIChatModel(
        model_name=model_config["model_name"],
        api_key=model_config["api_key"],
        client_kwargs={
            "base_url": model_config["api_base"]
        },
        generate_kwargs=model_config["generate_args"]
    )
    
    assistant = SimpleAgent(
        name="Assistant", 
        model=model, 
        sys_prompt="You are a helpful AI assistant running on the Beast's brain."
    )
    user = UserAgent(name="User")

    # Simple interaction
    print("Sending message...")
    msg = Msg(name="User", content="Hello! Can you hear me from the i3 NUC?", role="user")
    
    try:
        response = assistant(msg)
        # If assistant() returns a coroutine, await it? 
        # But AgentScope usually hides async or requires it? 
        # The error said 'coroutine' object has no attribute 'content'
        # which means assistant(msg) returned a coroutine.
        if asyncio.iscoroutine(response):
            response = await response
            
        print(f"\nResponse from Assistant:\n{response.content}")
    except Exception as e:
        print(f"\nError during communication: {e}")
        print("Check if LM Studio is running, firewall is open, and model is loaded.")

if __name__ == "__main__":
    main()
