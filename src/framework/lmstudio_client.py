"""
LMStudio Client — Unified LLM Interface
========================================

Upgraded client for LM Studio's new API protocol. Replaces raw OpenAI calls
with a purpose-built client that supports:

    1. The `integrations` field for MCP plugin discovery
    2. SSE streaming for real-time token delivery
    3. AbortController-style cancellation
    4. Automatic session history injection

Architecture Role:
    This is the PRIMARY interface between our agents and the LLM.
    All agent→LLM communication should flow through this client.

    Agent → LMStudioClient.chat()       → LM Studio /v1/chat/completions
    Agent → LMStudioClient.chat_stream() → LM Studio /v1/chat/completions (stream=True)
    Agent → LMStudioClient.embed()       → LM Studio /v1/embeddings

Protocol Reference:
    LM Studio v1 REST API:
        POST /v1/chat/completions  — Chat (with optional `integrations` for MCP)
        GET  /v1/models            — List loaded models
        POST /v1/embeddings        — Embeddings
"""

import json
import logging
import httpx
from typing import List, Dict, Optional, AsyncGenerator, Any

logger = logging.getLogger(__name__)


# ==========================================================================
# Section 1: Configuration
# ==========================================================================

# Default Beast configuration — pulls from centralized config
from backend.config import cfg

DEFAULT_CONFIG = {
    "base_url": cfg.BEAST_API_BASE,
    "api_key": cfg.BEAST_API_KEY,
    "model": cfg.BEAST_MODEL_NAME,
    "timeout": 120.0,
    "temperature": 0.7,
    "max_tokens": 2048,
}


# ==========================================================================
# Section 2: MCP Integration Helpers
# ==========================================================================

def make_plugin_integration(plugin_id: str) -> Dict:
    """
    Create an `integrations` entry for a pre-configured MCP plugin.
    The plugin must exist in LM Studio's mcp.json.

    Args:
        plugin_id: The plugin identifier, e.g. "mcp/scarab-skills"

    Returns:
        Dict compatible with the LM Studio `integrations` field.
    """
    return {"type": "plugin", "id": plugin_id}


def make_ephemeral_integration(server_url: str) -> Dict:
    """
    Create an `integrations` entry for an ephemeral (per-request) MCP server.
    The server does NOT need to be in mcp.json — LM Studio discovers it at runtime.

    Args:
        server_url: The SSE endpoint, e.g. "http://localhost:8000/mcp/sse"

    Returns:
        Dict compatible with the LM Studio `integrations` field.
    """
    return {"type": "ephemeral_mcp", "server_url": server_url}


# ==========================================================================
# Section 3: The Client
# ==========================================================================

class LMStudioClient:
    """
    Async HTTP client for LM Studio's v1 API.

    Supports:
        - Standard chat completions
        - SSE streaming with real-time token yield
        - MCP integrations (plugin and ephemeral)
        - Embeddings
        - Request cancellation

    Usage:
        client = LMStudioClient()
        response = await client.chat([{"role": "user", "content": "Hello"}])
        print(response)

        # With streaming:
        async for chunk in client.chat_stream(messages):
            print(chunk, end="", flush=True)

        # With MCP tools:
        response = await client.chat(messages, integrations=["mcp/scarab-skills"])
    """

    def __init__(self, config: Dict = None):
        """
        Initialize the client.

        Args:
            config: Override keys from DEFAULT_CONFIG. Accepts:
                     base_url, api_key, model, timeout, temperature, max_tokens
        """
        self.config = {**DEFAULT_CONFIG, **(config or {})}
        self.base_url = self.config["base_url"]
        self.headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.config['api_key']}"
        }

    # ------------------------------------------------------------------
    # 3a. Standard Chat Completion (non-streaming)
    # ------------------------------------------------------------------

    async def chat(
        self,
        messages: List[Dict],
        model: str = None,
        integrations: List[str] = None,
        temperature: float = None,
        max_tokens: int = None,
    ) -> str:
        """
        Send a chat completion request and return the full response text.

        Args:
            messages:     OpenAI-format message list.
            model:        Override the default model.
            integrations: List of MCP plugin IDs to attach (e.g. ["mcp/scarab-skills"]).
            temperature:  Override default temperature.
            max_tokens:   Override default max_tokens.

        Returns:
            The assistant's response text.
        """
        payload = self._build_payload(messages, model, integrations, temperature, max_tokens, stream=False)

        async with httpx.AsyncClient(timeout=self.config["timeout"]) as client:
            response = await client.post(
                f"{self.base_url}/chat/completions",
                headers=self.headers,
                json=payload,
            )
            response.raise_for_status()
            data = response.json()
            return data["choices"][0]["message"]["content"]

    # ------------------------------------------------------------------
    # 3b. Streaming Chat Completion (SSE)
    # ------------------------------------------------------------------

    async def chat_stream(
        self,
        messages: List[Dict],
        model: str = None,
        integrations: List[str] = None,
        temperature: float = None,
        max_tokens: int = None,
    ) -> AsyncGenerator[str, None]:
        """
        Stream a chat completion. Yields text chunks as they arrive.

        Usage:
            async for token in client.chat_stream(messages):
                print(token, end="")

        Args:
            messages:     OpenAI-format message list.
            model:        Override the default model.
            integrations: List of MCP plugin IDs.
            temperature:  Override temperature.
            max_tokens:   Override max_tokens.

        Yields:
            str: Individual text tokens as they arrive from the LLM.
        """
        payload = self._build_payload(messages, model, integrations, temperature, max_tokens, stream=True)

        async with httpx.AsyncClient(timeout=None) as client:
            async with client.stream(
                "POST",
                f"{self.base_url}/chat/completions",
                headers=self.headers,
                json=payload,
            ) as response:
                async for line in response.aiter_lines():
                    if not line.startswith("data: "):
                        continue
                    if "[DONE]" in line:
                        break
                    try:
                        data = json.loads(line[6:])
                        delta = data["choices"][0]["delta"].get("content", "")
                        if delta:
                            yield delta
                    except (json.JSONDecodeError, KeyError, IndexError):
                        continue

    # ------------------------------------------------------------------
    # 3c. Embeddings
    # ------------------------------------------------------------------

    async def embed(self, text: str, model: str = None) -> List[float]:
        """
        Generate an embedding vector for the given text.

        Args:
            text:  The input text to embed.
            model: Override the embedding model name.

        Returns:
            List of floats representing the embedding vector.
        """
        payload = {
            "input": [text.replace("\n", " ")],
            "model": model or self.config["model"],
        }

        async with httpx.AsyncClient(timeout=self.config["timeout"]) as client:
            response = await client.post(
                f"{self.base_url}/embeddings",
                headers=self.headers,
                json=payload,
            )
            response.raise_for_status()
            data = response.json()
            return data["data"][0]["embedding"]

    # ------------------------------------------------------------------
    # 3d. Model Listing
    # ------------------------------------------------------------------

    async def list_models(self) -> List[Dict]:
        """Retrieve the list of currently loaded models from LM Studio."""
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(
                f"{self.base_url}/models",
                headers=self.headers,
            )
            response.raise_for_status()
            return response.json().get("data", [])

    # ------------------------------------------------------------------
    # 3e. Internal Helpers
    # ------------------------------------------------------------------

    def _build_payload(
        self,
        messages: List[Dict],
        model: str = None,
        integrations: List[str] = None,
        temperature: float = None,
        max_tokens: int = None,
        stream: bool = False,
    ) -> Dict:
        """Construct the API request payload."""
        payload = {
            "model": model or self.config["model"],
            "messages": messages,
            "temperature": temperature or self.config["temperature"],
            "max_tokens": max_tokens or self.config["max_tokens"],
            "stream": stream,
        }

        # Attach MCP integrations if specified
        if integrations:
            payload["integrations"] = [
                make_plugin_integration(pid) if not pid.startswith("http")
                else make_ephemeral_integration(pid)
                for pid in integrations
            ]

        return payload
