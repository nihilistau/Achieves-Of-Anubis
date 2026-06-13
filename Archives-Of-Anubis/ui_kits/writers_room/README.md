# Writer's Room — UI Kit

The Lead Writer's character codex. Recreates the editor in `src/frontend/public/writers_room.html`, rebuilt in the tomb-tablet palette: warm-stone slabs with corner notches, journal-serif italic carrying the editable lore, Orbitron chrome carrying the UI commands.

## Layout (1280 × 860)

```
┌──────────────────────────────────────────────────────────────────────────────┐
│  𓂀 ARCHIVES OF ANUBIS · WRITER'S ROOM       VOL III · FOLIO 02 / 04     ← FIELD │  ← top bar
├──────────────┬──────────────────────────────────────────┬──────────────────────┤
│  ROSTER      │  CHARACTER CODEX                          │  THE COUNCIL         │
│              │                                           │                      │
│  [Theron]    │  ┌────┐  IOLA MARSH                       │  ◐ Lead Writer       │
│  [Iola ✦]    │  │ 𓂀 │  · Mage · Antechamber              │     Aurelia          │
│  [Corwen]    │  └────┘                                   │                      │
│  [Clio]      │                                           │  TONE                │
│              │  DESIGNATION ─────────────────────────────│  [Tragic ✦] [Heroic] │
│              │  Iola Marsh                · MAGE         │  [Sinister][Acad.]   │
│              │                                           │                      │
│              │  PERSONALITY ─────────────────────────────│  [ GENERATE DRAFT ]  │
│              │  [Patient ×] [Skeptical ×] [+ trait]      │                      │
│              │                                           │  ┌── PROPOSED FOLIO──│
│              │  APPEARANCE ──────────────────────────────│  │ Personality       │
│              │  ┃ Slight build. Left hand is taped…      │  │ · Patient · Sleep…│
│              │                                           │  │ Appearance        │
│              │  BACKSTORY ───────────────────────────────│  │ ┃ Slight build…   │
│              │  ┃ Read mathematics at Newnham, expelled… │  │ Backstory         │
│              │                                           │  │ ┃ Read mathemat…  │
│              ├───────────────────────────────────────────┤  │ [Discard] [Apply] │
│              │  ● Folio dirty       [Revert] [Commit]    │  └──────────────────│
├──────────────┴──────────────────────────────────────────┴──────────────────────┤
│  ● UPLINK · COUNCIL    14,022 SCROLLS    CRITIC: IDLE   SESSION 01:42:08      │  ← status
└──────────────────────────────────────────────────────────────────────────────┘
```

## Files

```
ui_kits/writers_room/
├── README.md
├── index.html              — React + Babel loader (CDN)
├── styles.css              — wr-prefixed component classes
└── WritersRoom.jsx         — single-file app (~360 lines)
```

The kit reads tokens from `../../colors_and_type.css` and pulls icons from `../../assets/icons/*.svg` at boot.

## What's faked

- **Roster** — four canned party members (Fighter, Mage, Rogue, Cleric). PEN% is a fictional "folio completion" score.
- **Lead Writer agent** — `onGenerate` waits 1.4s and returns a pre-written draft for the active character + tone (only Iola has all four tones authored; other characters fall back to a generic Scientific-Horror stub).
- **Status bar metrics** — Vector store size, critic/judge states, session timer are all static.
- **Trait chips** — the `×` removes a trait, but the `+ trait` button is visual-only; no inline-add UI yet.

## What's real

- **Tomb-tablet chrome** — every panel, button, plate uses the warm-stone gradient, sepia border, double inset, and corner notches.
- **Two-voice typography** — Orbitron chrome (panel titles, button rune-text, eyebrow labels in uppercase wide-tracked aged-gold), Share Tech Mono for status / values, **IM Fell English italic for every piece of editable lore and every line the Writer proposes.**
- **Active-state ladder** — selected roster card glows gold-notch-on-stone; active tone pip lights scarab; preview panel arrives wrapped in a gold-rule frame with corner notches in `--scarab`.
- **Dirty / saved state** — the foot indicator transitions through `synchronised → dirty (scarab pip pulses) → committed (gold pip)` as the operator types and saves.
- **Thinking strip** — when the Writer is composing, a serif-italic line with a hieroglyph "thinking glyph" sits where the preview will land; the strip fades to a dashed empty-state when idle.
- **CRT warm-scanlines** drift over the whole room at low opacity.

## Customising

- **Party**: edit `PARTY_INIT` in `WritersRoom.jsx`. Each member carries an `icon` name (must match an SVG in `assets/icons/`), a `pen_pct` for the roster card meta-line, and a starting `identity` object (`personality[]`, `appearance`, `backstory`).
- **Tones**: edit `TONES`. Each is `{ id, ttl, sub }`; `sub` is the journal-italic explainer rendered under the title.
- **Canned drafts**: extend `CANNED` with `[characterId][toneId] = { personality, appearance, backstory }` to give a character their own pre-written drafts; otherwise falls back to `FALLBACK_GEN`.
- **Frame size**: change `.wr-room { width / height }` in `styles.css`. Default 1280 × 860 matches the design system preview surface.

## Not yet

- **Inline trait-add** — the `+ trait` chip needs a small popover with an input + a curated trait library (Stoic, Greedy, Paranoid, etc.) gated to one tap.
- **Diff view** — when applying a generated folio over an existing one, show the operator what changed (current behaviour silently overwrites).
- **Live LLM stream** — the real Lead Writer hits the local model and streams tokens; the kit drops a fixed-delay canned response.
- **Multi-folio compare** — overlay two characters side by side to enforce tonal coherence across the party.
