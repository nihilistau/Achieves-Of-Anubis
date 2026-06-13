# Archives of Anubis — Design System

> *"The corridor extends 14.2 meters before terminating in a wall that was not there six minutes ago."* — The Judge Agent

This is the design system for **Archives of Anubis**, a next-generation text-based RPG that fuses the deterministic, grid-based dungeon crawl of the 1987 Macintosh classic *Scarab of Ra* with a **Local LLM Council** — a swarm of specialised AI agents (Proposer, Critic, Judge, Evaluator, GameMaster) that narrate every action in real-time using Lovecraftian "Scientific Horror" prose.

The name is no accident: **Anubis weighs the heart of the dead against Ma'at's feather of truth.** That is also what the Council does. Every narrative line the Proposer drafts is weighed against the **Archives** — the RAG vector store of lore — by the Critic, the Judge, and the Evaluator. Only what survives the scale reaches the player.

Everything runs locally. The party walks a grid through the Great Pyramid; the Curse Phase escalates from Whispers → Stalking → Convergence; five enemy archetypes hunt them; the agents describe it all in the voice of a 1920s Oxford archaeology journal.

> **Heritage note:** the upstream codebase is still named `RaConstruct` / `Scarab of Ra` in its file paths, titles, and lore docs. *Scarab of Ra* survives as the in-world artifact the party is hunting — the amulet they must retrieve from the Chamber. The **brand and game title** is *Archives of Anubis*; the **MacGuffin** is still the scarab.

---

## Product surfaces

The codebase ships four working frontends. The design system covers all of them.

| Surface              | File                                           | Audience                       | Role                                                        |
|----------------------|------------------------------------------------|--------------------------------|-------------------------------------------------------------|
| **Agentic Canvas**   | `src/frontend/public/index.html`               | The player at a desktop        | Primary game view — grid, party, inventory, command line.   |
| **Field Terminal**   | `src/frontend/public/mobile.html`              | The player on a phone          | Touch-first D-pad, HUD overlays, scanlines.                 |
| **Writer's Room**    | `src/frontend/public/writers_room.html`        | The player / dungeon master    | Edit character backstories; ask the Lead Writer agent.      |
| **Agent Council**    | `src/frontend/public/admin.html`               | The dev / observer             | 2.5D top-down room where the agents physically "talk."      |

## Sources

This system was reverse-engineered from a single attached codebase, mounted read-only:

- `RaConstruct/` — full repo (FastAPI backend, AgentScope multi-agent framework, vanilla HTML/JS frontend, lore markdown, game rules).
- Local copies of the four frontends are kept here in `source/` for reference while editing this system.
- No Figma file. No external brand book. **The frontends and the lore documents in `docs/lore/` are the canonical brand.**

No production assets (logos, illustrations, photography) shipped with the repo — the character portraits in `src/frontend/public/{fighter,mage,rogue}.png` are placeholder SVGs and the only image (`user/NotebookLM Mind Map.png`) is a research diagram, not artwork. **Iconography is currently emoji-driven** (see ICONOGRAPHY below).

---

## CONTENT FUNDAMENTALS

The brand has **two distinct voices**, used in different surfaces. They never mix in the same sentence.

### Voice 1 — System Voice (UI chrome)
The interface is a **field-grade scientific instrument**. Labels are short, declarative, uppercase or Title Case. No exclamation points. No friendliness. The player is an operator; the UI reports.

- `SYSTEM UPLINK` · `MANUAL OVERRIDE` · `VISUALIZER` · `FIELD TERMINAL` · `COUNCIL` · `WRITERS` · `TASKS: 0 PENDING`
- Buttons are commands: `Save` · `Load` · `Reset Game` · `Generate` · `Leave`
- Help text is terse, with technical hints: `Type /help for commands`, `Awaiting Telemetry...`, `GRID: 10x10`
- Casing: **UPPERCASE** for panel headers and buttons (with `letter-spacing: 0.10–0.20em`); Title Case for object names; lowercase for `/slash-commands`.
- Pronouns: the UI does not use "you." It uses "PARTY", "PLAYER", "OPERATOR". Second person only appears in narration.

### Voice 2 — Narrator Voice (Director / GameMaster output)
This is the **Scientific Horror** dialect — Lovecraft meets a 1923 Oxford archaeology journal. Defined in `docs/lore/narrative_craft.md` and enforced by the Critic + Judge agents. Six rules govern it:

1. **Measurements over adjectives.** *"The wall was 14 degrees colder than the corridor behind."* — not *"ice-cold."*
2. **Official-record language.** *"No explanation has been recorded in the official excavation reports."* — not *"nobody understood."*
3. **The body notices first.** Hair rising. Smell of ozone. Compass turning slowly. Sensation before emotion.
4. **Absence as horror.** Silence where sound should be. Pages missing from a journal. A shadow that does not move with the light source.
5. **Clinical distance.** The narrator observes and records; the narrator does not scream.
6. **Never name the fear.** Survivors call the Mummy "the Custodian" in field notes — not "the Mummy."

Sample (correct):
> *"Three expedition members who looked directly at the scarab held in the Commissioner's hand reported visual disturbances lasting between 2 and 14 minutes. No physiological cause was identified."*

Sample (incorrect):
> *"The scarab was cursed with ancient Egyptian magic and drove them mad."*

### Casing & punctuation
- **Headings**: UPPERCASE with wide tracking. Use `text-shadow` for the phosphor pulse.
- **Body**: sentence case in monospace. Em-dashes and parentheses are preferred over commas for clauses, mimicking field-journal notation.
- **In-world capitalised terms** are reserved: *The Mummy, The Scarab, The Curse, The Custodian, The Field of Reeds, The Chamber.*
- **No emoji in narration**, ever. Narration is serif italic on dark; emoji is reserved for UI tool icons (see Iconography).
- **Numbers**: precise to one decimal where measured — *"14.2 meters"*, *"3.5 oil units."* Round numbers in stats panels (`HP 100/100`).

### Vibe
Cold. Forensic. Patient. The pyramid is not malicious; it is a *mechanism*. The tomb does not attack — it **reveals**. The horror is *realization*, not *intrusion*.

---

## VISUAL FOUNDATIONS

### Palette philosophy — the tomb-tablet
The brand is a single warm-stone palette. **Gold and parchment carry signal; copper and sepia carry chrome; ember carries danger.** No blue, no green, no neon. Every surface reads as something carved or inlaid — a slab in a torch-lit chamber, not a glowing terminal.

| Channel              | Hex        | Role                                                                  | Tokens                                  |
|----------------------|------------|-----------------------------------------------------------------------|-----------------------------------------|
| **Scarab Gold**      | `#ffd633`  | The brand mark, the player token, live narrator output, primary CTAs. | `--scarab`, `--accent`                  |
| **Aged Gold**        | `#c9a14a`  | Headings, button rune-text, panel titles, focus rings.                | `--gold`, `--gold-deep`                 |
| **Faded Amber**      | `#ce9178`  | Class labels, second-tier accents, "warning" without alarm.           | `--accent-deep`                         |
| **Parchment**        | `#e8dcc0`  | All body text, journal copy, stat values.                             | `--parchment`, `--parchment-2`          |
| **Copper**           | `#a89668`  | Secondary state, dim labels, captions.                                | `--copper`                              |
| **Stone & Sepia**    | `#6b5a44` → `#3a3024` → `#2d2519` | Borders, rules, corner notches, dim separators.    | `--stone-1`, `--stone-2`, `--sepia`, `--sepia-dim` |
| **Ember**            | `#a85a5a`  | Danger text, HP critical, combat, error logs.                         | `--ember`, `--ember-deep`               |
| **Oxblood**          | `#5a2d24`  | Danger borders, severe state frames.                                  | `--oxblood`                             |

Backgrounds are a stack of warm near-blacks — not cool: `#000` (void) → `#0c0a07` (page) → `#14110c` (recessed) → `#1a1610` (button face). The slab gradient `#1a1610 → #0c0a07` is the default surface for any raised element.

> **Legacy aliases:** the original code shipped phosphor-green (`--text`) and electrum-cyan (`--highlight`) terminal accents. These tokens are kept in `colors_and_type.css` but remapped onto Parchment and Aged Gold so old source HTML keeps working. **Do not use them in new work** — pick a token from the table above.

### Typography
Four families, each with a job. Never substitute one for another.

| Family             | Role                                                            | Where                               |
|--------------------|-----------------------------------------------------------------|-------------------------------------|
| **Orbitron**       | Display + UI labels. Wide tracking (`0.18–0.22em`), uppercase, **aged-gold**. | Panel headers, button rune-text, eyebrows. |
| **Share Tech Mono**| Body text, telemetry, command input, logs.                       | Default for `body` on every game UI. |
| **IM Fell English**| In-world narration, NPC dialogue, character names on the party card. | Director / GameMaster output, NPC modal, journal copy. *Substitute — see "Font substitutions" below.* |
| **Segoe UI**       | OS chrome only — Writer's Room, Admin canvas dev tooling.        | Reserved for non-player surfaces.   |

Headings carry a soft gold glow (`text-shadow: 0 0 6px rgba(201,161,74,0.3)`) — never a hard white glow. Body monospace gets no shadow.

### Backgrounds & textures
- **Tomb radial** (`var(--tomb-radial)`): `radial-gradient(circle at center, #111 0%, #000 100%)` — sits behind the play area.
- **Torch glow** (`var(--torch-glow)`): warm radial overlay (`rgba(255,150,50,0.15)` → `rgba(0,0,0,0.9)`) drawn via `::after` over the game canvas. This is the lantern.
- **Scanlines** (`var(--scanlines)`): paired horizontal + chromatic-aberration vertical lines at low opacity (~0.1). Mobile-only by default.
- **Grid dots** (`var(--grid-dots)`): two-stop radial dot grid on the Admin "stage" — the council room floor.
- **No photography. No illustrations.** The game is text-first. Backgrounds are gradients, dot grids, and glows — never imagery.

### Animation
Motion is sparse and meaningful. Three reusable curves:
- `--ease-base` — `cubic-bezier(0.2, 0.8, 0.2, 1)` — most transitions (panel hovers, log fade-in, player step).
- `--ease-pop` — `cubic-bezier(0.175, 0.885, 0.32, 1.275)` — speech bubbles, modal open. A small overshoot.
- Linear — only for ambient loops (the spinning portal exit, the floating enemy).

Named keyframes that the brand owns:
- `pulse-glow` (2s alternate) — player text-shadow oscillates `10px → 20px`, scale `1 → 1.1`. The "you are alive" signal.
- `float-enemy` (3s ease-in-out) — enemy translates `0 → -4px → 0`. The Mummy is restless.
- `exit-spin` (4s linear) — the portal rotates 360°.
- `fadeIn` (0.3s `--ease-base`) — `translateX(-10px) → 0` for log entries. Always slide *from the left.*
- `popIn` (0.3s `--ease-pop`) — `translateY(10px) scale(0.8) → 0,1` for speech bubbles.

No bounces beyond `--ease-pop`. No parallax. No scrolling-tied effects. Tempo is patient — the tomb does not hurry.

### Hover states
The brand owns a specific recipe: **background lifts to rgba(255,255,255,0.1)**, **border becomes `--highlight` cyan**, **text becomes white**, and the element gains `box-shadow: 0 0 10px rgba(0,255,204,0.3)` plus `text-shadow: 0 0 5px rgba(255,255,255,0.5)`. This is the "system acknowledges you" pulse. Apply to every button by default.

Char-card hover is gentler: just `border-color: #555` — a tile lighting up, not a button glowing.

NPC glyphs hover-scale to 1.2 with brighter text-shadow.

### Press states
Buttons translate down `2px` and drop their shadow: `transform: translateY(2px); box-shadow: none;` Mobile D-pad buttons go further — they fill with cyan (`background: var(--highlight); color: #000;`) and the chunky `0 4px 0 #000` "key" shadow collapses to `0 2px 0 #000`.

### Borders, radii, elevation
- **Standard border**: `1px solid var(--line)`. Hard-edged. Never `0.5px`, never dashed *except* on empty equipment slots.
- **Radii ladder**: 3px (inv slot) → 4px (button, log entry, default) → 6px (panel, input) → 8px (game canvas, modal, mobile HUD) → pill (resource bars only).
- **Shadows** are all dark and structural:
  - `--shadow-panel` — `0 4px 6px rgba(0,0,0,0.3)` — flat panels.
  - `--shadow-modal` — `0 0 50px rgba(0,0,0,0.9)` — modals float on a halo of black.
  - `--shadow-inset` — `inset 0 0 80px rgba(0,0,0,1)` — the tomb-interior depth on the play area.
  - `--shadow-key` — `0 4px 0 #000` — the chunky mobile D-pad keycap drop. Hard, not blurred.
- **Inner shadows** are used heavily — every dark recess (game container, log panel, input, walls) gets one. The world is *concave.*

### Transparency & blur
Rare. Only the mobile HUD uses `backdrop-filter: blur(8px)` over `rgba(20,20,20,0.8)` — it sits above the live grid, so it has to read through it. Desktop panels are opaque. Modals use full opacity (`rgba(15,15,15,0.98)`) — they pull focus, they don't whisper.

### Cards
- **Panel** (sidebar block): `1px solid --line`, `--bg-2` fill, `6px` radius, `10–15px` padding, `--shadow-panel` drop, `15px` bottom margin.
- **Char-card** (party member tile): `1px solid #333` → `#555` on hover, `--bg-3` fill, `4px` radius, flex row with `54×54` portrait + name/stat-bars on the right.
- **Inv-slot**: square (1:1 aspect via `padding-bottom: 100%`), `1px solid #333`, `--bg-3` fill, `3px` radius. Hover lifts to `#666` border + `#222` fill. Drag-over flips to cyan.

### Layout rules
- **Desktop**: three-column. Left sidebar `300px` (controls), right sidebar `340px` (party + inventory), main fluid.
- **Mobile**: vertical stack — `terminal-header` (40px) / live grid / D-pad `250px` / nav tabs `50px`. HUD panels float over the grid with `backdrop-filter`.
- **Modals**: absolutely positioned, `transform: translate(-50%, -50%)`, fixed widths (`450px` char modal, `300px` item modal, `500px` NPC modal, `600px` writer's room). Always centered. Never tile.

### Cursor & focus
- Inputs: `border-color: var(--highlight); box-shadow: 0 0 10px rgba(0,255,204,0.2);` on focus. Always cyan.
- Drag affordances: `cursor: grab` → `grabbing` on inventory items. Hover-over-droppable: `border-color: var(--highlight); background: #1a2a2a;`.

---

## ICONOGRAPHY

**The brand is currently emoji-driven.** This is deliberate — emoji renders in any browser without an asset pipeline, and the playful glyph contrast against the cold UI is part of the personality. There is **no icon font, no SVG sprite, no PNG icon set** in the repo.

Specific roles by emoji:

| Use                     | Glyphs                                             |
|-------------------------|----------------------------------------------------|
| **Brand mark**          | `𓂀` (U+13080, Eye of Horus / Wedjat). The full lockup is `𓂀 Scarab of Ra`. |
| **Player toolbar (spells)** | `🔥` Fireball · `❤️` Heal · `🛡️` Shield · `🎒` Inventory · `👁` Look · `💤` Rest · `⚙️` Command Centre |
| **D-pad / movement**    | `▲ ▼ ◀ ▶` (Unicode triangles), `👁` for the look key |
| **Status / agents (Admin)** | `🎩` GameMaster · `🎬` Director · `✍️` Writer · `📚` LoreKeeper · `💡` Proposer · `🧐` Critic · `⚖️` Judge · `📐` RuleExpert · `🔨` Arbiter · `🧙‍♂️` Merchant NPC |
| **In-world glyphs (grid)** | The Mummy, the Cobra, the Shadow, the Player, the Exit — all are Unicode characters chosen per archetype. Player uses scarab-gold, enemies use danger-red, NPCs use cyan, exit uses cursed-violet. |
| **Status dots**         | `●` (U+25CF) with hue: green = online, red = error, amber = idle. |

### Rules for adding iconography
1. **Reach for Unicode first.** Hieroglyph block (`U+13000–U+1342F`), miscellaneous symbols, and the standard emoji set are all on the table.
2. **Tinted, never decorative.** Apply colour via `color:` + `text-shadow:` to match the channel (gold for player, green for system, cyan for uplink).
3. **No SVG drawings of pyramids, scarabs, or pharaohs.** The brand is text-first. If imagery is needed, ask the user for real material — do not generate.
4. **Never put emoji in narration.** Narration is journal serif on dark; emoji belongs to UI controls only.

If a future surface needs a system icon that Unicode can't supply (e.g. a brand mark in a print piece), substitute from [Lucide](https://lucide.dev) at `1.5px` stroke — outlined, not filled, in `--text` green. **Flag the substitution** to the user.

---

## Font substitutions

- **Orbitron** — Google Fonts, ships in-system. ✓
- **Share Tech Mono** — Google Fonts, ships in-system. ✓
- **IM Fell English** — Google Fonts. **Substitute** for the journal voice. The original codebase used a fallback chain `"Times New Roman", serif` for NPC dialogue. IM Fell English is a closer match to the 1920s-archaeology-journal vibe and is free-licensed. *Flagging this to the user — if you have a specific narrative typeface in mind (Cormorant Garamond, EB Garamond, Crimson Pro all work), drop it into `fonts/` and update `--font-journal`.*

---

## Index

```
.
├── README.md                  — this document
├── SKILL.md                   — Agent-Skills entry-point (for Claude Code)
├── colors_and_type.css        — CSS tokens (colors, fonts, spacing, motion)
├── assets/                    — logos, hieroglyphs (Unicode-based; no raster art shipped yet)
├── source/                    — read-only snapshots of the canonical frontends
│   ├── index.html               (Agentic Canvas — desktop)
│   ├── mobile.html              (Field Terminal — phone)
│   ├── admin.html               (Agent Council — observer)
│   └── writers_room.html        (Writer's Room — character editor)
├── preview/                   — small HTML cards (~700×<400px) for the Design System tab
└── ui_kits/
    ├── game/                  — Agentic Canvas (desktop) as composable JSX
    │   ├── README.md
    │   ├── index.html
    │   └── components/*.jsx
    ├── mobile/                — Field Terminal (phone) — single-file React app
    │   ├── README.md
    │   ├── index.html
    │   ├── styles.css
    │   └── MobileTerminal.jsx
    ├── writers_room/          — Lead Writer character codex (1280 × 860)
    │   ├── README.md
    │   ├── index.html
    │   ├── styles.css
    │   └── WritersRoom.jsx
    └── agent_council/         — 2.5D top-down council deliberation (1280 × 860)
        ├── README.md
        ├── index.html
        ├── styles.css
        └── AgentCouncil.jsx
```
