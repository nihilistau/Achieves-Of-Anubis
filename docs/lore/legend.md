# The Legend of the Scarab — Lore Foundation Document

# =====================================================

# This document is the canonical source of truth for the game world mythology

# It is indexed by the RAG system (ChromaDB/SQLite vector store) and referenced

# by the Narrative Council's Critic and Judge agents to ensure lore consistency

#

# Format: Free-form markdown — headings become semantic chunks for retrieval

## The Great Pyramid of Ra

The Pyramid stands not as a tomb, but as a **machine** — a vast, sand-scoured engine
built to process the passage of souls from the mortal plane to the Field of Reeds.
It was constructed in 2580 BCE by order of Pharaoh Khufu, though later scholars
believe the inner sanctum—the Chamber of the Scarab—predates the pyramid itself by
a full century.

The pyramid is oriented with surgical precision toward a star that no longer exists
in modern astronomical charts. Carter's 1923 expedition noted unusual electromagnetic
interference within the third sub-level, causing compass needles to rotate freely.
No explanation has been recorded in the official excavation reports.

---

## The Scarab of Ra

The Scarab is a palm-sized amulet of carved black granite, inlaid with electrum and
a gemstone of unknown geological origin—deep amber in color, with a shifting interior
luminescence observed only in total darkness.

**Properties (documented):**

- Contact with the Scarab causes mild hallucinations in approximately 40% of documented
  individuals. Duration: 2–14 minutes.
- In the presence of the dead, the Scarab's surface temperature drops measurably.
- Three expedition members who held the Scarab for extended periods reported "hearing
  the desert breathe."

**Properties (undocumented / classified by the British Museum):**

- Cross-referenced field notes suggest the Scarab may function as a key to a mechanism
  beneath the Chamber floor.

---

## The Curse of the Scarab

The curse is not metaphorical. It is mechanical.

The ancient priests who engineered the pyramid embedded biological and psychological
traps within the structure designed to degrade human cognition and physiology over time.

**Phase 1 — Awareness (Turns 1–15):** Subtle wrongness. The hieroglyphs seem to shift.
The smell of ozone intensifies near certain walls. Shadows do not quite track light sources.

**Phase 2 — Manifestation (Turns 16–45):** The Mummy becomes active. It is not an
animated corpse in the romantic sense — it is a curator, a guardian process awakened
by the electromagnetic disturbance caused by living beings in the lower sanctums.
It moves at the precise pace needed to be heard, not seen.

**Phase 3 — Convergence (Turns 46+):** The pyramid begins to seal. Exits close.
The air thickens. The Scarab's luminescence intensifies. Those who reach this phase
without extracting the Scarab are never found.

---

## The Entities

### The Mummy (Guardian Process)

Not undead in the classical sense. The Mummy is a preserved human body maintained
by the pyramid's internal systems — a desiccated caretaker animated by mechanisms
that predate modern understanding of electricity.

- **Behavior**: Stalking. It moves every second turn. It does not rush.
- **Weakness**: Sustained bright light disrupts its activation protocol.
- **Attack**: A touch from the Mummy inflicts the Pharaoh's Touch — the joints stiffen,
  food and water are metabolized at double speed due to elevated cortisol response.

### The Cobra (Sentinel Trap)

Found coiled within alcoves and behind false walls. Does not move until triggered.
Venom causes systemic degradation: 1 HP per turn until treated with Antidote Powder
or the remedy found in the Journal of Dr. Hargreaves (Lower Chamber).

### The Shadow (Spectral Construct)

Observed only at light levels below 30% (Oil < 300 units). Appears in peripheral vision.
Cannot interact with physical objects. Can, however, extinguish an unguarded lantern.
Fear response logged in every expedition member who encountered one.

---

## The Expedition Party — 1926

**Dr. Evelyn Hargreaves** — Archaeologist, Oxford. Primary find. Disappeared on Day 12.
Her journal was recovered near the 3rd sub-level. Pages 40–67 are missing.

**Wilhelm Frey** — German engineer. Specialized in structural analysis of ancient sites.
Notes on the Chamber of the Scarab describe a "second floor" not visible from the entrance.

**Rami Al-Amin** — Local guide and translator. The only member to voluntarily exit
before the Convergence. His account is the basis for the expedition's classified
summary filed with the British Museum.

---

## Architecture of the Dungeon

**Level 1 — The Antechamber**: Open corridors. Sand on the floor. Safe zones exist
near the entrance columns. Oil lamps still function here.

**Level 2 — The Hall of Records**: Long galleries lined with hieroglyphs. The Cobra
is first encountered here. Echo effects caused early expedition members to believe
they were being followed when alone.

**Level 3 — The Lower Sanctum**: Temperature drops 8°C compared to surface.
Electromagnetic anomalies increase. The Mummy's activation range expands to 5 tiles.

**Level 4 — The Chamber of the Scarab**: The final room. The object sits on a plinth
of polished black granite. The curse fully activates upon proximity.

---

## Game Items — Lore Anchors

**The Lantern**: Expedition-standard brass oil lantern. Carter's models, 1924.
Critical for suppressing Phase-2 entities. Oil measured in units (1000 max).

**Antidote Powder**: Prepared by Dr. Hargreaves from ground alabaster and a compound
found in the Cobra's own bile. Applied topically. One dose per wound.

**Chalk**: Used by Dr. Hargreaves to mark walls. In-game: marks tiles as explored.
The AI Director acknowledges chalk marks in narration.

**Papyrus Fragments**: Lore pickups. Each fragment adds a new chunk to the RAG index,
expanding the Critic agent's ability to validate narrative accuracy in real time.

---

## Tone Guide for the Narrative Council

The tone of *Scarab of Ra* is **Scientific Horror**:

- Events are described clinically, then something is slightly, undeniably wrong.
- Adjectives are precise, not florid. "The wall was 14 degrees colder" not "the wall was ice-cold."
- Characters notice things that cannot be explained. They do not scream.
- The pyramid is older than memory. Treat it as such.

**Avoid**: "ancient Egyptian magic", dramatic sorcerer villain tropes, mummies that speak.
**Embrace**: Mechanism, temperature, electromagnetic language, sensory wrongness, silence.
