import sys
import os
import asyncio
from typing import List, Optional

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))

import agentscope
from agentscope.agent import AgentBase, UserAgent
from agentscope.message import Msg
from agentscope.model import OpenAIChatModel
from agentscope.rag import KnowledgeBase
# We need a store and embedding model. 
# For prototype, we'll try to mock or use a simple one if available.
# Since we don't have a local embedding service running yet (Beast handles LLM but maybe not embeddings endpoint properly),
# we will implement a "Mock" Knowledge Base or a simple keyword-based one if vector DB fails.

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

class SimpleRAGAgent(AgentBase):
    def __init__(self, name, model, sys_prompt, lore_path):
        super().__init__()
        self.name = name
        self.model = model
        self.sys_prompt = sys_prompt
        self.lore_path = lore_path
        self.knowledge = self._load_lore()

    def _load_lore(self) -> str:
        """Simple RAG: Load text into memory and append relevant parts to context."""
        try:
            with open(self.lore_path, 'r', encoding='utf-8') as f:
                return f.read()
        except Exception as e:
            return f"Error loading lore: {e}"

    async def reply(self, x: Msg = None) -> Msg:
        # Simple "Context Stuffing" RAG for now (since we lack a vector DB setup)
        # In a real scenario, we'd embed the query and retrieve chunks.
        
        # Prepare Prompt
        full_prompt = f"""
{self.sys_prompt}

### Lore / Context
{self.knowledge}

### User Input
{x.content}
"""
        messages = [
            {"role": "system", "content": "You are the Keeper of Legends."},
            {"role": "user", "content": full_prompt}
        ]
        
        try:
            res = self.model(messages)
            if asyncio.iscoroutine(res):
                res = await res
            content = res.text if hasattr(res, 'text') else str(res)
        except Exception as e:
            print(f"[Warning] LLM Call Failed: {e}")
            print("[Info] Falling back to Mock Response for testing.")
            content = f"MOCK RESPONSE: I heard you ask '{x.content}'. According to the lore, the curse is real. (LLM Unavailable)"
            
        return Msg(name=self.name, content=content, role="assistant")

async def async_main():
    print("Initializing AgentScope RAG Test...")
    agentscope.init(project="RaConstruct", name="RAGTest", logging_level="INFO")

    # Setup Model
    model = OpenAIChatModel(
        model_name=model_config["model_name"],
        api_key=model_config["api_key"],
        client_kwargs={
            "base_url": model_config["api_base"]
        },
        generate_kwargs=model_config["generate_args"]
    )

    # Agent
    lore_file = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'docs', 'lore', 'legend.md'))
    
    agent = SimpleRAGAgent(
        name="LoreKeeper",
        model=model,
        sys_prompt="You are an ancient librarian. Answer questions about the Scarab of Ra based on the lore provided.",
        lore_path=lore_file
    )
    
    # Test Query
    questions = [
        "What is the curse?",
        "Tell me about the enemies.",
        "Who is Apophis?"
    ]
    
    for q in questions:
        print(f"\nUser: {q}")
        msg = Msg(name="User", content=q, role="user")
        res = await agent(msg)
        print(f"Keeper: {res.content}")

if __name__ == "__main__":
    asyncio.run(async_main())
