
# Scarab of Ra: Agentic Roguelike

![License](https://img.shields.io/badge/license-MIT-blue.svg)
![Python](https://img.shields.io/badge/python-3.10+-green.svg)

**Scarab of Ra** is a text-based RPG that uses Large Language Models (LLMs) to dynamically narrate a procedural dungeon crawl. It demonstrates the "Hard/Soft" architecture pattern for AI games.

## Features
- 🏰 **Procedural Dungeons**: Every run is different.
- 🤖 **AI Director**: An agent that watches you play and writes the story in real-time.
- ��️ **Robust Engine**: Traditional roguelike mechanics (Hunger, Combat, Stats) ensure fair play.
- 📜 **Lore Injection**: The AI consults a static lore database to keep descriptions consistent.

## Quick Start

### Prerequisites
- Python 3.10+
- An LLM provider (Local LM Studio, Ollama, or OpenAI Key)

### Installation
1. Clone the repository.
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Set your API Key:
   - Linux/Mac: `export LM_STUDIO_API_KEY="your-key"`
   - Windows: `$env:LM_STUDIO_API_KEY="your-key"`

### Running the Game
```bash
python scripts/game_loop.py
```

## Documentation
- [Agent Framework](docs/AGENTS.md)
- [Game Manual](docs/GAME_MANUAL.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Dev Log](docs/DEVLOG.md)

## Project Structure
- `src/game/`: The deterministic rules engine.
- `src/agents/`: The LLM-driven narrative agents.
- `data/`: Lore files and Save games.

## Contributing
See `CONTRIBUTING.md` (Coming Soon).

