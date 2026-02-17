# Architecture Documentation

## System Overview
Scarab of Ra is a **Hybrid Architecture** combining a deterministic Game Engine with a probabilistic Narrative Layer.

### Diagram
```mermaid
graph TD
    User[Player/Client] --> API[FastAPI / CLI]
    API --> Game[ScarabOfRaGame Facade]
    
    subgraph "Hard Engine (Deterministic)"
        Game --> State[GameState DataClass]
        Game --> Gen[WorldGenerator]
        Game --> Logic[Movement/Combat Logic]
    end
    
    subgraph "Soft Engine (Probabilistic)"
        Game --> Council[Narrative Council]
        Council --> Director[Director Agent (LLM)]
        Director --> Lore[Lore Database (RAG)]
    end
    
    Logic -- "Event Signal" --> Council
    Council -- "Narrative Text" --> Game
```

## Data Persistence
- **Format**: JSON
- **Location**: `data/saves/`
- **Strategy**: Full state dump.
- **Security**: Filenames validated against regex `^[\w\-\.]+$` to prevent path traversal.

## Async Implementation
- **Goal**: Move all I/O bound Agent calls to `asyncio`.
- **Current State**: 
  - `DirectorAgent.reply` is `async`.
  - `NarrativeCouncil` has a bridge method (`_deliberate_llm`) that attempts to handle the sync/async boundary.
  - **Future Work**: Convert `ScarabOfRaGame` methods to `async def`.

## Directory Structure
```
src/
├── agents/         # AI Logic
│   ├── council.py  # Orchestrator
│   └── director.py # LLM Interface
├── game/           # Core Logic
│   └── engine.py   # State & Rules
├── backend/        # API (FastAPI)
└── utils/          # Helpers
```
