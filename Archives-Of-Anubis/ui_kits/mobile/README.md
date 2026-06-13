# Mobile Field Terminal — UI Kit

The touch-first companion view to the Agentic Canvas. Recreates the Field Terminal that ships in `src/frontend/public/mobile.html`, rebuilt in the tomb-tablet palette with SVG iconography.

## Layout (420 × 860 portrait)

```
┌──────────────────────────────┐
│  𓂀  SCARAB · L1 · TURN 042  │  ← term-header (36px)
├──────────────────────────────┤
│ ┌──────┐               ┌────┐│
│ │ HP   │               │PHA ││  ← hud-party (left) / hud-phase (right)
│ │ FOOD │               │II  ││     both float over the live grid with
│ │ OIL  │               └────┘│     backdrop-blur
│ └──────┘                     │
│                              │
│         [scrolling tomb      │
│          grid centered on    │
│          the player]         │
│                              │
│  "No explanation has been    │  ← narrator strip (italic serif)
│   recorded in the official…" │
├──────────────────────────────┤
│  ┌──┐  ┌──┬──┬──┐  ┌──┐      │
│  │🜂│  │  │▲ │  │  │🜂│      │  ← d-pad area (230px)
│  │☥│  │◀ │𓁹 │▶ │  │☥│      │     left: 2 quick-slot items
│  └──┘  │  │▼ │  │  │🛡│      │     center: stone 3×3 d-pad
│        └──┴──┴──┘  └──┘      │     right: spell ring
├──────────────────────────────┤
│   FIELD   PACK  REST   LOG   │  ← nav tabs (52px)
└──────────────────────────────┘
```

## Files

```
ui_kits/mobile/
├── README.md
├── index.html              — React + Babel loader (CDN)
├── styles.css              — sk-prefixed component classes
└── MobileTerminal.jsx      — single-file app (~280 lines)
```

The kit reads tokens from `../../colors_and_type.css` and pulls icons from `../../assets/icons/*.svg` at boot.

## What's faked

- **Movement** — arrow keys and D-pad move `@` (scarab token); turn counter advances; the grid pans behind the player rather than the player moving on a static grid (the original codebase swings either way, the centered-pan reads better at phone scale).
- **Narrator** — five canned Scientific-Horror lines cycle on each step.
- **HUD stats** — static (HP 72/100, Food 88/100, Oil 320). Wire to a state store when you swap in the real engine.
- **Spells / quick-slots** — visual only; one slot shows a `3`-turn cooldown overlay.
- **Tabs** — Field / Pack / Rest / Log. `Pack` opens the inventory overlay; the others are stubs.
- **Inventory overlay** — 4×5 grid; 8 items populated, 4 empty slots.

## What's real

- **Tomb-tablet chrome** — every panel, button, slot uses the same warm-stone gradient, sepia border, double-rule inset, and corner notches as the other UI surfaces.
- **CRT scanlines** drift across the whole device via a `::before` pseudo on `.mobile-frame`. Tinted warm (sepia / copper / oxblood) rather than the original red/green/blue chromatic-aberration.
- **Backdrop blur** on the floating HUD panels (`hud-party`, `hud-phase`).
- **Lit-lantern torch glow** as a radial overlay on the field.
- **D-pad keycaps** with the hard 3px plate drop, gold-rune face, scarab-lit center for the Look key.
- **Spell hotkeys** — small stone slabs with SVG glyphs in aged gold; cooldown overlays are translucent dark tablets.
- **Narrator strip** — `IM Fell English` italic, scarab-gold smart-quote glyphs, left-aligned gold rule.

## Customising

- **Map**: edit `MAP` (7×9, 0 = floor, 1 = wall).
- **Entities**: edit `ENTITIES_BASE`. Each carries an `icon` name (must match an SVG in `assets/icons/`) and a `kind` (`player` | `enemy` | `npc` | `exit`) which drives its tint and animation channel.
- **Narrator lines**: edit `NARR_LINES`.
- **Frame size**: change `.mobile-frame { width / height }` in `styles.css`. Default 420 × 860 (slightly larger than an iPhone 14 to keep readable padding).

## Not yet

- **Pinch-to-zoom** on the grid.
- **Swipe-to-move** gestures (the original codebase has this on the roadmap — Phase 4.2).
- **WebSocket narrator stream** — currently swaps the line on every step, deterministically.
