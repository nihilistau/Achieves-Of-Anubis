<div align="center">
  <img src="user/NotebookLM Mind Map.png" alt="Scarab of Ra Cover" width="100%" />

  <h1>𓂀 Archives of Anubis</h1>
  <p><i>A Multi-Agent, LLM-Driven Reimagining of the 1987 Macintosh Classic, Scarab of Ra.</i></p>

  <p>
    <a href="https://github.com/nihilistau/Achieves-Of-Anubis/actions"><img src="https://img.shields.io/badge/build-passing-brightgreen.svg" alt="Build Status"></a>
    <a href="https://img.shields.io/badge/python-3.13-blue.svg"><img src="https://img.shields.io/badge/python-3.13-blue.svg" alt="Python Version"></a>
    <a href="https://img.shields.io/badge/framework-AgentScope-orange.svg"><img src="https://img.shields.io/badge/framework-AgentScope-orange.svg" alt="AgentScope"></a>
    <a href="https://img.shields.io/badge/license-MIT-purple.svg"><img src="https://img.shields.io/badge/license-MIT-purple.svg" alt="License"></a>
  </p>
</div>

---

## 📖 Overview

**Archives of Anubis** is a next-generation text-based RPG. We have taken the deterministic, grid-based dungeon crawling logic of the 1987 classic *Scarab of Ra* and fused it with a dynamic **Local LLM Council**.

Instead of reading pre-baked text like *"You find a lantern"*, every single action in the game is narrated in real-time by an autonomous system of AI Agents. They watch your deterministic state (HP, Oil, Location) and generate rich, Lovecraftian "Scientific Horror" descriptions based on a massive, vectorized lore database.

The tomb fights back: a **Curse Phase** system escalates tension across three stages (Whispers, Stalking, Convergence), five distinct **enemy archetypes** with unique behaviors hunt you across five themed dungeon levels, and a **spell system** with real mechanical effects gives your party tools to survive.

> *"The corridor extends 14.2 meters before terminating in a wall that was not there six minutes ago."* — The Judge Agent

---

## 🏗️ The Multi-Agent Architecture

The brain of the game is powered by the **AgentScope Multi-Agent Framework** and is entirely local-first.

1. **The Game Engine** (Deterministic): Grid movement, combat with 5 enemy archetypes, spells, inventory, curse phase tracking.
2. **The Proposer Agent**: Drafts narrative options using lore context from the RAG database.
3. **The Critic Agent**: Ensures historical and lore accuracy against Egyptian Mythology.
4. **The Judge Agent**: Selects and refines output against a 6-point quality rubric (tone, lore, atmosphere, length, clarity, character).
5. **The Evaluator Agent**: Scores outputs and triggers automatic retries if quality falls below threshold.

<details>
<summary><b>View The Full Architecture Diagram</b></summary>
<br>

*Player Input -> Hard Engine (mechanics + curse phase) -> Proposer (with RAG lore) -> Critic (tone/lore check) -> Judge (quality rubric) -> Evaluator (score, retry if <0.6) -> Frontend WebSockets*

See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) for deep technical details.
</details>

---

## ⚡ Quick Start: Local Installation

We strongly believe in **Local Inference**. Your data doesn't go to OpenAI. The entire council, RAG system, and web server runs on your local machine using LM Studio.

### Prerequisites

* **Python 3.13**
* **LM Studio** (Bridged to `127.0.0.1:1234`)
* *(Optional)* **ComfyUI** (Bridged to `127.0.0.1:8188`) for image generation.

### 1. Clone & Install

```bash
git clone https://github.com/nihilistau/Achieves-Of-Anubis.git
cd Achieves-Of-Anubis
python -m venv venv
venv\Scripts\activate   # On Windows
pip install -r requirements.txt
```

### 2. Seed the Database

Before the agents can narrate, they need lore. Ingest the markdown rules into the vector store:

```bash
python scripts/seed_lore.py all
```

### 3. Start the Server

Run the unified boot script, which fires up the FastAPI backend and links to LM Studio:

```powershell
./scripts/start.ps1
```

### 4. Play

Open your browser and navigate to `http://localhost:8000`.

---

## 📚 Master Documentation Map

Our documentation is highly structured for both Human Developers and AI coding assistants.

### For Developers

* 🛠️ **[System Architecture](docs/ARCHITECTURE.md)**: The tech stack and data flow.
* 💾 **[Data & RAG Ingestion](docs/DATA_AND_INGESTION.md)**: How the Vector database operates and how to ingest new documents.
* 🤖 **[Agent Pipeline](docs/AGENTS.md)**: Details on the Director, Critic, and Game Master LLMs.
* 🚀 **[Long Term Vision](docs/LONG_TERM_VISION.md)**: The roadmap to v1.0.

### For AI Agents

* 🛑 **[AGENT ONBOARDING MANUAL](docs/AGENT_ONBOARDING.md)**: **CRITICAL.** If you are an AI assistant (Claude, GPT, Gemini) operating on this repository, you must read this document first. It contains the golden rules for modifying our codebase.

---

## 🧪 Tech Stack Highlights

* **Backend**: `FastAPI`, `Uvicorn`, Python 3.13
* **AI Framework**: `AgentScope`
* **Local Inference**: `openai` python client (pointed to local LM Studio server)
* **Storage**: In-Memory Vector Store (`numpy` based cosine similarity clustering)
* **Frontend**: Vanilla HTML5/JS/CSS Canvas (No bloat, pure speed)
* **Voice**: Local `Piper TTS` inference for rapid game barks.

---

## 🎮 Game Mechanics

### Survival Stats
| Stat | Max | Depletes From |
|---|---|---|
| **HP** | 100 | Combat, traps, starvation |
| **Mana** | 50 | Spells |
| **Food** | 100 | −1 per 5 turns |
| **Water** | 100 | −2 per 5 turns |
| **Sanity** | 100 | Terrifying events, darkness |

### Curse Phase System
Turn-based escalation that reshapes the narrative and enemy behaviour:
- **Whispers** (turns 0–15) — Unease and shadows
- **Stalking** (turns 16–45) — Tangible dread, enemy spawns increase
- **Convergence** (turns 46+) — Full horror, all archetypes active

### Enemies
**Common**: Cobra (venom), Shadow (mana drain), Tomb Scorpion (paralysis), Tomb Bat (disease).
**Elite**: The Mummy (invincible, herding behaviour), Hollow One (deep levels only).

### Spells
Cast with `cast <spell_name>`. All spells are mana-gated:
| Spell | Cost | Effect |
|---|---|---|
| Light | 5 | Illuminates room without oil |
| Heal | 10 | Restores 20 HP |
| Fireball | 15 | AoE damage to all room enemies |
| Shield | 20 | Damage reduction for next combat |

---

## 🤖 AgentScope — The Narrative Council

The project uses **[AgentScope](https://github.com/modelscope/agentscope)**, Alibaba's open-source multi-agent framework, to orchestrate the narrative pipeline. Agents communicate via standardised `Msg` objects and are grouped into specialist teams.

### Agent Teams

**Story Writers Team** (`temperature: 0.8`)
- *The Proposer* — Generates creative narrative drafts; eccentric, high-variance
- *The Director* — Foreboding tone; short sentences, shadows, and sensory detail

**Rules & Lore Team** (`temperature: 0.1`)
- *The Historian* — Connects the RAG lore DB to the prose; flags anachronisms
- *The Rules Lawyer* — Rejects text that contradicts the live `GameState`

**Evaluators & Judges Team** (`temperature: 0.1`)
- *The Critic* — Produces a JSON scorecard: Tone, Lore Accuracy, Length, Atmosphere
- *The Magistrate* — Final node; selects the best draft, applies HTML/Markdown formatting

### Orchestration Flow

```mermaid
graph TD
    A[Engine Event] --> B[Proposer A: Action Focus]
    A --> C[Proposer B: Horror Focus]
    B --> D[Rules Lawyer: Verify State]
    C --> D
    D --> E[Historian: Inject Lore]
    E --> F[Critic: JSON Scorecard]
    F --> G{Score ≥ 0.6?}
    G -- Yes --> H[Magistrate: Final Format]
    G -- No --> A
    H --> I[Frontend UI]
```

### Advanced: Ticket Bidding & Speculative Ingest

To maximise throughput on a single 12 GB VRAM GPU, the council uses a **Ticket Bidding System** — agents bid on processing slots based on which model is currently loaded in VRAM, eliminating cold-swap delays. While the Proposer writes, the Historian concurrently pre-fetches RAG context for the *next* likely turn (Speculative Retrieval).

A **Speculative Narrative** layer — inspired by LM Studio's speculative decoding — sends a skeleton description from a tiny 0.5B model within ~50 ms, followed by an 8B "Beast" refinement for atmospheric depth.

---

## 🖥️ Hardware Reference

Designed for local consumer hardware. Reference setup: **Intel NUC 11 Extreme ("Beast Canyon")**

| Component | Spec |
|---|---|
| CPU | Intel Core i9-11900KB |
| RAM | 32 GB DDR4 |
| GPU | NVIDIA RTX 2060 **12 GB VRAM** |

The 12 GB buffer runs a quantized 8B model (`Q4_K_M`) with 32k context, or two concurrent 3B agents. LM Studio's KV cache keeps the full agent loop under 1 second. For remote/mobile play, `lms link` tunnels the inference endpoint to thin clients transparently.

---

<div align="center">
  <i>"Those who disturb the dust of the Void shall become dust themselves, but their souls shall wander the geometric halls forever."</i>
</div>
