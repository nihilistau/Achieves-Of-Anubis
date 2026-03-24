<div align="center">
  <img src="user/NotebookLM Mind Map.png" alt="Scarab of Ra Cover" width="100%" />

  <h1>𓂀 Scarab of Ra: The AI Narrative Engine</h1>
  <p><i>A Multi-Agent, LLM-Driven Reimagining of the 1987 Macintosh Classic.</i></p>

  <p>
    <a href="https://github.com/your-repo/ScarabOfRa/actions"><img src="https://img.shields.io/badge/build-passing-brightgreen.svg" alt="Build Status"></a>
    <a href="https://img.shields.io/badge/python-3.13-blue.svg"><img src="https://img.shields.io/badge/python-3.13-blue.svg" alt="Python Version"></a>
    <a href="https://img.shields.io/badge/framework-AgentScope-orange.svg"><img src="https://img.shields.io/badge/framework-AgentScope-orange.svg" alt="AgentScope"></a>
    <a href="https://img.shields.io/badge/license-MIT-purple.svg"><img src="https://img.shields.io/badge/license-MIT-purple.svg" alt="License"></a>
  </p>
</div>

---

## 📖 Overview

**Scarab of Ra** is a next-generation text-based RPG. We have taken the deterministic, grid-based dungeon crawling logic of the 1987 classic and fused it with a dynamic **Local LLM Council**.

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
git clone https://github.com/your-username/ra-construct.git
cd ra-construct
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
<div align="center">
  <i>"Those who disturb the dust of the Void shall become dust themselves, but their souls shall wander the geometric halls forever."</i>
</div>
