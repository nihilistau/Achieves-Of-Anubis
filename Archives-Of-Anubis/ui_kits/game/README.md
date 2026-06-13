# Scarab of Ra — Game UI Kit (Agentic Canvas)

A pixel-faithful, **componentised** recreation of the desktop game frontend that ships in `src/frontend/public/index.html`. The original is a 1900-line single-file vanilla JS app; this kit splits it into composable React components that mock the *visual* and *interaction* surface of the game without the WebSocket / RAG / LLM backend.

## What's faked
- Movement: walls + arrow-keys / D-pad / `north south east west` commands move `@` and bump the turn counter.
- Command line: `/help`, `cast <spell>`, `look`, `pause`, `save`, `load` all push log entries.
- Narrator: cycles through six canned Scientific-Horror passages (GM tint + journal italic).
- Party + Inventory: three characters, eight inventory items — click to "use", which logs a line.

## What's real (visually)
- The exact three-column layout (`300 / fluid / 340`).
- All panel chrome — borders, headers with `text-shadow` glow, `--shadow-panel` drop.
- Game canvas with `--torch-glow` overlay + inset depth shadow.
- Player `pulse-glow`, enemy `float-enemy`, exit `exit-spin` animations.
- Log entries (`sys` / `gm` / `nar` serif / `err`) with their `fadeIn` slide.
- Char-card party tiles, 5-wide inventory grid, command toolbar.

## Files
```
ui_kits/game/
├── README.md
├── index.html                       — loader; pulls React + Babel from CDN
├── styles.css                       — sk- prefixed component classes (read tokens from ../../colors_and_type.css)
└── components/
    ├── Primitives.jsx               — Panel · Button · AgentStatus · StatusReadout · Hints
    ├── GameGrid.jsx                 — 10x10 tomb canvas
    ├── Party.jsx                    — CharCard · Party · InventoryGrid
    ├── LogPanel.jsx                 — the GameMaster transcript
    ├── CommandInput.jsx             — Toolbar · CommandInput · ManualOverride
    └── AgenticCanvas.jsx            — full shell, all wired together
```

## Customising
- **Map**: edit `seedMap` in `AgenticCanvas.jsx` — `0` is floor, `1` is wall.
- **Party**: edit `seedParty` — `tint` drives the portrait glow.
- **Narrator lines**: edit `NARR` to add canned passages.
- **Curse phase**: change the `StatusReadout` `CURSE` colour to escalate the visual tension. `--accent-deep` (Whispers) → `var(--accent)` (Stalking) → `var(--danger)` (Convergence).

## Not yet covered
- **Mobile Field Terminal** (`source/mobile.html`) — separate kit, todo.
- **Writer's Room** + **Admin Council** — secondary surfaces with their own design language; not yet componentised.
- **NPC modal** + **character details modal** + **Visualizer image gen** — present as buttons but not opened in this version.
