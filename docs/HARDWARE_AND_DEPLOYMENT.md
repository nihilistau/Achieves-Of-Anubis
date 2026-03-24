# Deployment & Hardware Architecture

## Executive Summary

Scarab of Ra's AI architecture is designed heavily around local execution, prioritizing privacy, zero-latency inference, and unmetered experimentation. To achieve the "Swarm" of specialized agents, we leverage specific consumer-grade hardware and bleeding-edge local inference software.

---

## 1. The Hardware: "The Beast Canyon"

The core inference engine runs on a dedicated **Intel NUC 11 Extreme ("Beast Canyon")**.

### Hardware Specifications

* **CPU**: Intel Core i9 (11900KB) - Provides high single-thread performance for the synchronous Hard Engine and async orchestration overhead.
* **RAM**: 32GB DDR4 - Crucial for holding massive context windows and simultaneously loading the OS, game state, and smaller LLMs in system memory when VRAM spills over.
* **GPU**: NVIDIA RTX 2060 (12GB VRAM Edition) - The workhorse. The 12GB VRAM buffer is exactly enough to run a highly quantized 8B model (like Llama-3-8B-Instruct Q4_K_M) with a massive 32k context window, or concurrently run two small 3B specialized agents.

---

## 2. Software Stack: LM Studio 0.4.1

We enforce the use of **LM Studio 0.4.1+** to manage our models due to its specific feature set that enables the AgentScope Swarm.

### 2.1 The v1 Endpoint API

LM Studio exposes an OpenAI-compatible `/v1/chat/completions` endpoint. This allows AgentScope's `OpenAIChatModel` wrappers to connect seamlessly without rewriting core Python logic.

* **Base URL**: `http://localhost:1234/v1`
* **API Key**: `lm-studio` (Ignored locally)

### 2.2 Specular Decoding

To achieve the rapid, rapid-fire text generation required for real-time gaming, we utilize LM Studio's **Specular Decoding**.

* **Mechanism**: A tiny "draft" model (e.g., a 1.5B parameter model) predicts the next tokens, and the main "target" model (e.g., an 8B model on the RTX 2060) verifies them in parallel.
* **Result**: Generates text 2x to 3x faster than standard auto-regressive decoding, allowing the "Proposer -> Critic -> Judge" loop to execute in under 1 second.

### 2.3 Remote Mirroring (`lms link`)

For development flexibility, the Beast Canyon acts as a headless inference server, and the LM Studio CLI orchestrates the connection.

* **Architecture**: The FastAPI backend (`src/backend/app.py`) runs locally and points to `http://127.0.0.1:1234/v1` (or `localhost`).
* **Transparent Routing**: By using the LM Studio CLI command `lms link`, the local machine securely tunnels requests to the Beast Canyon. The backend is completely unaware it's talking to a remote machine; LM Studio handles loading the remote models as if they were local.
* **Benefit**: Offloads heat and compute from the thin client (like a laptop or tablet) while preserving zero-config code on the backend.

---

## 3. The Multi-Agent Load Balancing

To run multiple Agents (Story Writers, Rules Writers, Evaluators) on a single 12GB VRAM GPU, we use a **Ticket Bidding System**.

### The Ticket Bidding System

Because we cannot load 5 distinct models simultaneously into 12GB VRAM, the models are aggressively swapped, or they heavily utilize a singular "Generalist" model prompted with different system instructions.

1. **The Queue (`/api/v1/workflow/queue`)**: When the Engine generates an event, the orchestrated tasks (Propose, Critique, Format) are placed in an async queue.
2. **The Bid**: Agents "bid" on the tickets. If the `Critic` agent's required model is currently loaded in the VRAM via LM Studio's pre-load capabilities, it bids highest and processes immediately.
3. **Context Caching**: LM Studio 0.4.1 caches the KV (Key-Value) states. When switching between the "Proposer" prompt and the "Critic" prompt on the *same* underlying LLM weights, the cached tokens allow instantaneous switching without reprocessing the entire lore database.

### API Architecture Style

```mermaid
graph TD
    A[ScarabOfRa Game Engine] -->|Event Trigger| B(FastAPI Backend)
    B -->|Async Queue| C{Ticket Bidding System}
    C -->|Task: Write Story| D[AgentScope: Story Team]
    C -->|Task: Verify Lore| E[AgentScope: Evaluator Team]
    D --> F[LM Studio v1 API]
    E --> F
    F -->|Specular Decoding| G[(RTX 2060 12GB VRAM)]
    G -->|Response| B
    B -->|WebSocket| H[Player Frontend]
```
