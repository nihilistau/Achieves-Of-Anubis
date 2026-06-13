# Agent Council — UI Kit

The 2.5D top-down "council room" — where the nine agents of the Local LLM Council are physically positioned in chambers carved into the pyramid floor. Recreates the observer view in `src/frontend/public/admin.html`, rebuilt in the tomb-tablet palette: three chambers (Engine / Archives / Council), a central altar holding the artifact under deliberation, agents as glyph-tokens that pulse gold when speaking with journal-italic thought bubbles bubbling up.

## Layout (1280 × 860)

```
┌──────────────────────────────────────────────────────────────────────────────┐
│ 𓂀 ARCHIVES OF ANUBIS · AGENT COUNCIL    SESSION · CYCLE · PHASE II    ● LIVE │  ← top bar
├────────────────┬─────────────────────────────────────────────────────────────┤
│ AGENT LOG      │ ┌── THE SPEAKEASY · ENGINE ──┐  ┌── THE ARCHIVES · LORE ─┐  │
│                │ │                            │  │                       │  │
│  [JUDGE]       │ │   ◯       ◯                │  │   ◯                   │  │
│   Lore 0.91.   │ │   GM      Director          │  │  LoreKeeper           │  │
│   Tone 0.84.   │ │                            │  │                       │  │
│   ...          │ └────────────────────────────┘  │           ◯           │  │
│                │             ╔══════╗            │         Writer        │  │
│  [PROPOSER]    │             ║  𓂀  ║            └───────────────────────┘  │
│   Draft: …     │             ║Scarab║                                       │
│                │             ╚══════╝                                       │
│  [CRITIC]      │ ┌───── HIGH COUNCIL · LOGIC ──────────────────────────┐   │
│   "Slow" is …  │ │   ◯       ◯       ◯       ◯       ◯                 │   │
│                │ │ Proposer Critic  Judge  RuleExp  Arbiter             │   │
│ ──────────────  │ └──────────────────────────────────────────────────────┘   │
│ SCORECARD #2027│                                                              │
│  Overall 8.4/10│   "Lore accuracy 0.91. Tone match 0.84. The line stands."    │ ← bubble
│  Tone   ████ 84│                                                              │
│  Lore   █████91│                                                              │
│  Action ███  78│                                                              │
│ ──────────────  │                                                             │
│ [❚❚ PAUSE][→ STEP]                                                            │
├────────────────┴─────────────────────────────────────────────────────────────┤
│  ● UPLINK · COUNCIL    PHI-3 7/9 IDLE    14,022 SCROLLS    TURN 042  #2027   │ ← status
└──────────────────────────────────────────────────────────────────────────────┘
```

## Files

```
ui_kits/agent_council/
├── README.md
├── index.html              — React + Babel loader (CDN)
├── styles.css              — ac-prefixed component classes (~660 lines)
└── AgentCouncil.jsx        — single-file app (~240 lines)
```

The kit reads tokens from `../../colors_and_type.css` and pulls icons from `../../assets/icons/*.svg` at boot.

## What's faked

- **Deliberation script** — a 9-step canned cycle (GameMaster → Director → LoreKeeper → Proposer → Critic → RuleExpert → Judge → Arbiter → Writer) repeats every ~34s at 3.8s per step. The original codebase streams real agent utterances from `/api/admin/logs`; this kit replays a hand-written deliberation in the brand voice.
- **Agents** — the same nine archetypes as the source (`GameMaster`, `Director`, `Writer`, `LoreKeeper`, `Proposer`, `Critic`, `Judge`, `RuleExpert`, `Arbiter`). Fixed chamber positions; no live movement between rooms.
- **Scorecard** — one canned Evaluator scorecard with deterministic component scores. Updates when the Judge fires its step.
- **Session clock** — increments locally; not synced to the engine.

## What's real

- **Tomb-tablet chamber chrome** — every chamber is a warm-stone slab with sepia border + four corner notches, in the brand's channel colour:
  - Speakeasy → `--accent-deep` (faded amber)
  - Archives → `--gold` (aged gold)
  - High Council → `--scarab` (scarab gold, with a faint outer glow)
- **Agent tokens** — circular discs with the icon in `--gold`. When `talking`, the disc lifts to `--scarab`, gains an outward gold ring pulse, and its name plate flips from copper to scarab with the corner notches.
- **Thought bubbles** — `IM Fell English` italic on a parchment-stone gradient, framed in gold with corner notches. The tail and the small `ROLE` tag at the top match the brand vocabulary. Bubbles pop with `--ease-pop`, never bounce.
- **Central altar** — the scarab icon under a breathing gold halo. The Scarab of Ra is the in-world MacGuffin — placed at the centre of every cycle, weighed every cycle.
- **Live log** — newest entry sits at the top with a scarab left-rule and parchment text; previous entries fade to sepia + parchment-2.
- **Scorecard** — Orbitron eyebrow labels, monospace numbers, narrow warm meters that ladder from `--gold-deep → --gold → --scarab` once a metric crosses 80.
- **Pause / Step controls** — chunky stone buttons matching the rest of the brand.

## Customising

- **Script**: edit `SCRIPT` in `AgentCouncil.jsx`. Each entry is `{ agent, msg, score? }`. When a step carries a `score: { overall, tone, lore, action }`, the telemetry strip updates on that beat.
- **Agents**: edit `AGENTS`. Each carries an `icon` (matches a file in `assets/icons/`), a chamber tag, and `(x, y)` pixel coords on the 960 × 772 stage.
- **Step cadence**: change `STEP_MS` (default `3800`).
- **Chamber positions**: edit `.ac-chamber.engine` / `.archives` / `.council` in `styles.css`. The altar always tracks the stage centre.

## Not yet

- **Live websocket stream** — currently a deterministic loop; the real admin view long-polls `/api/admin/logs`.
- **Knowledge-base modal** — the source's "Bookshelf → open the Archives" lore browser. Could land as a panel that slides over the Archives chamber.
- **Movement** — agents stay in their assigned chambers. The original is also static, but the brand metaphor supports a "Proposer walks to the Archives" sequence on cross-chamber references.
- **Scorecard history** — only the latest one is visualised; the original repo has a metrics table modal.
