# Scarab of Ra - Development Plan

## Overview
This project is a decentralized, agentic roguelike game and AI assistant system spanning three devices:
1.  **The Beast (i9 NUC)**: Heavy compute server (LM Studio, ComfyUI, CosyVoice3). IP: `192.168.8.150`
2.  **Hub (i3 NUC)**: Control center, primary interface, "AnythingLLM" host, custom Agent Canvas.
3.  **Edge (Mobile)**: Remote interface.

## Architecture

### Agents (AgentScope)
-   **GameMasterAgent**: The core logic handler. Integrates with the Game Engine and routes requests.
-   **DirectorAgent**: Responsible for narrative consistency, tone, and lore integration. Uses RAG.
-   **ImageGenAgent**: Interfaces with ComfyUI on the Beast to generate visual artifacts.
-   **Manager/Router**: Orchestrates the system (To Be Implemented).

### Backend (FastAPI)
-   Exposes REST endpoints for Game State, Actions, and Tools.
-   Serves the Frontend Canvas.
-   Manages Agent lifecycles.
-   **Mock Mode**: A development flag to run without the heavy backend (Beast) for UI/Logic testing.

### Frontend (HTML/JS Canvas)
-   **Modular Panels**: Game View, Log, Status, Visualizer.
-   **Real-time Updates**: Polling (future: WebSockets) for game state.
-   **Control Panel**: Direct access to underlying tools (Image Gen, etc.).

## Roadmap

### Phase 1: Foundation (Completed)
- [x] Project Scaffolding & AgentScope Setup.
- [x] Basic Game Engine (Roguelike Logic).
- [x] Backend API (FastAPI).
- [x] Frontend Canvas (Modular Design).

### Phase 2: Agents & Intelligence (In Progress)
- [x] **GameMaster**: RAG-enabled logic.
- [x] **Director**: Narrative generation.
- [x] **ImageGen**: ComfyUI integration skeleton.
- [ ] **CosyVoice**: Audio integration.
- [ ] **Manager**: High-level orchestration.

### Phase 2.5: RPG Mechanics & UI Polish (Completed)
- [x] **Rule Framework**: Classes & Items.
- [x] **Party System**: Basic recruitment.
- [x] **Advanced UI**: 3-Column Layout.

### Phase 3: Deep Systems & Agent Committees (Current Focus)
- [ ] **Character Depth**:
    - [x] Expanded Data Model (Personality, Ideology, Backstory, Lineage).
    - [ ] GUI for detailed creation (The "Writer's Room" panel).
- [ ] **Agent Committees (The "Council")**:
    - [ ] Framework for multi-agent deliberation (Proposer, Critic, Judge).
    - [ ] Implement a "Narrative Council" for generating story beats.
    - [ ] Implement a "Rules Council" for adjudication.
- [x] **Persistence & Memory**:
    - [x] Save/Load Game functionality (JSON/File-based first).
    - [ ] Conversation History RAG (Summarization & Retrieval).
    - [ ] Detailed Stat Tracking.
- [ ] **Game Lifecycle**:
    - [ ] Start/Stop/Pause states.
    - [ ] Main Menu integration.

### Phase 4: Integration & Polish
- [ ] Connect Real ComfyUI (Verify `192.168.8.150:8188`).
- [ ] Implement robust RAG with ChromaDB/Vector Store.
- [ ] Mobile-responsive UI tweaks.
- [ ] Advanced Game Mechanics (Inventory, Combat).

## Usage
1.  **Start Backend**: `python src/backend/app.py`
2.  **Access UI**: Open `http://localhost:8000`
3.  **Config**: Edit `src/backend/app.py` to toggle `USE_MOCK_LLM`.
