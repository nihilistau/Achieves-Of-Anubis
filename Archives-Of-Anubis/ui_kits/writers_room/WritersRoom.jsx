/* ============================================================
   Archives of Anubis — Writer's Room
   The Lead Writer agent helps the operator flesh out character
   identity (personality / appearance / backstory) in tone with
   the Scientific-Horror narrative voice.
   ============================================================ */

const { useState, useEffect, useRef } = React;

// ---- Party roster (canned, mirrors the original repo's three-class lineup) ----
const PARTY_INIT = [
  {
    id: 'theron',
    name: 'Theron Vale',
    char_class: 'Fighter',
    icon: 'shield',
    pen_pct: 86,
    last_edit: '14:02',
    identity: {
      personality: ['Stoic', 'Loyal', 'Slow-spoken'],
      appearance:
        'Broad-shouldered. Sun-darkened forearms taped at the wrist; a long scar from cheekbone to jaw, kept clean-shaven so the line is read first.',
      backstory:
        'Former bodyguard to the Vandermeer expedition of 1921. The official record states he was the only member who returned. No interview was granted; the notes he supplied to the British Museum are written in pencil, in capitals, and were not signed.',
    },
  },
  {
    id: 'iola',
    name: 'Iola Marsh',
    char_class: 'Mage',
    icon: 'fireball',
    pen_pct: 41,
    last_edit: 'just now',
    identity: {
      personality: ['Patient', 'Skeptical'],
      appearance: '',
      backstory: '',
    },
  },
  {
    id: 'corwen',
    name: 'Corwen Pike',
    char_class: 'Rogue',
    icon: 'lantern',
    pen_pct: 12,
    last_edit: '02 d',
    identity: { personality: [], appearance: '', backstory: '' },
  },
  {
    id: 'sister-clio',
    name: 'Sister Clio',
    char_class: 'Cleric',
    icon: 'heal',
    pen_pct: 0,
    last_edit: 'unwritten',
    identity: { personality: [], appearance: '', backstory: '' },
  },
];

const TONES = [
  { id: 'tragic',   ttl: 'Tragic',   sub: 'Lovecraftian — measured grief, official records, things the journals will not say outright.' },
  { id: 'heroic',   ttl: 'Heroic',   sub: 'Pulp adventure — bandoliered courage, a flask of brandy, a sketchbook of close calls.' },
  { id: 'sinister', ttl: 'Sinister', sub: 'Cultist — devotion without comfort. The scarab is not a relic; it is a contract.' },
  { id: 'academic', ttl: 'Academic', sub: 'Scholar — six languages, no time for the others. Cited footnotes for every recollection.' },
];

// Per-class / per-tone canned generations. The real Lead Writer hits an LLM;
// these stay deterministic and on-brand.
const CANNED = {
  iola: {
    tragic: {
      personality: ['Patient', 'Skeptical', 'Sleeps four hours', 'Records measurements'],
      appearance:
        'Slight build. Left hand is taped, three of its fingers stained the colour of old ink — no solvent has been identified that removes it. She does not say which.',
      backstory:
        'Read mathematics at Newnham, expelled in her third year. The committee returned no statement. She joined the expedition in Cairo, paying her own passage; her trunk was opened at the port and contained nothing but graph paper, charcoal, and a copper bowl 11.4 centimetres across.',
    },
    heroic: {
      personality: ['Patient', 'Quick to laugh', 'Light sleeper', 'Steady at altitude'],
      appearance:
        'Wears her hair short; a man\u2019s expedition coat tailored at the cuffs. Carries a pocket compass on a leather lanyard that she will not let anyone else touch.',
      backstory:
        'Joined the expedition after dragging two surveyors out of a flash flood in the Atlas range; the surveyors recommended her in a letter she has never read. She prefers ascents to descents and is the only member of the party who can navigate a sandstorm without a lantern.',
    },
    sinister: {
      personality: ['Patient', 'Sleepless', 'Quietly devoted', 'Reads aloud'],
      appearance:
        'Her hands are cold to the touch in any weather; this has been independently noted in two members\u2019 journals. She braids a single strand of her own hair into a knot she calls the seventh.',
      backstory:
        'Initiated into the Order of the Open Eye in Alexandria in 1919. The order does not list her among its members; she remembers the names of all twelve who do. She joined the expedition because the scarab was promised her, and not the other way around.',
    },
    academic: {
      personality: ['Patient', 'Bilingual (Coptic / Greek)', 'Cites everything', 'Sleeps in libraries'],
      appearance:
        'Steel-rimmed spectacles, repaired at the bridge with thread. A leather portfolio that has not left her body in 41 consecutive days, by her own count.',
      backstory:
        'Doctoral thesis (Cambridge, 1921) on the lacunae in the Pyramid Texts; viva voce examined by Petrie in person. Refused a fellowship to join the expedition; the refusal letter cited only that she had \u201csomething to verify\u201d and named no source.',
    },
  },
};

// Fallback for any class/tone not pre-written
const FALLBACK_GEN = {
  personality: ['Reticent', 'Observant', 'Sleeps in fragments'],
  appearance:
    'Field-grade boots, repaired twice at the heel. A linen wrap at the left wrist, not removed since the Antechamber.',
  backstory:
    'Joined the expedition after the third member declined. No interview is on record. The duffel he/she/they brought aboard the steamer was weighed at 14.2 kilograms and was not opened at customs.',
};

// ---- Icon loader (same pattern as the mobile kit) ----
const iconCache = {};
async function loadIcons(names) {
  await Promise.all(names.map(async (n) => {
    if (iconCache[n]) return;
    try {
      const txt = await fetch('../../assets/icons/' + n + '.svg').then(r => r.text());
      iconCache[n] = txt;
    } catch (e) { iconCache[n] = ''; }
  }));
}
function Icon({ name, className, style }) {
  if (!iconCache[name]) return <span className={className} style={style}></span>;
  return <span className={className} style={style} dangerouslySetInnerHTML={{ __html: iconCache[name] }} />;
}

// ---- The Writer's Room ----
function WritersRoom() {
  const [ready, setReady] = useState(false);
  const [party, setParty] = useState(PARTY_INIT);
  const [activeId, setActiveId] = useState('iola'); // start on the partially-drafted scribe
  const [tone, setTone] = useState('tragic');
  const [thinking, setThinking] = useState(false);
  const [preview, setPreview] = useState(null);
  const [dirty, setDirty] = useState(false);
  const [savedNow, setSavedNow] = useState(false);

  useEffect(() => {
    loadIcons([
      'logo','writer','scarab','shield','fireball','heal',
      'lantern','rest','lorekeeper','look','inventory','judge','critic','proposer',
    ]).then(() => setReady(true));
  }, []);

  const active = party.find(c => c.id === activeId);

  const updateIdentity = (patch) => {
    setParty(p => p.map(c => c.id === activeId
      ? { ...c, identity: { ...c.identity, ...patch } }
      : c));
    setDirty(true);
    setSavedNow(false);
  };

  const onGenerate = () => {
    if (!active) return;
    setThinking(true);
    setPreview(null);
    setTimeout(() => {
      const charBucket = CANNED[active.id] || {};
      const draft = charBucket[tone] || FALLBACK_GEN;
      setPreview({ tone, ...draft });
      setThinking(false);
    }, 1400);
  };

  const onApply = () => {
    if (!preview) return;
    updateIdentity({
      personality: preview.personality,
      appearance: preview.appearance,
      backstory: preview.backstory,
    });
    setPreview(null);
  };

  const onSave = () => {
    setDirty(false);
    setSavedNow(true);
    setTimeout(() => setSavedNow(false), 2800);
  };

  const removeTrait = (t) => {
    updateIdentity({ personality: active.identity.personality.filter(x => x !== t) });
  };

  if (!ready) {
    return (
      <div className="wr-room">
        <div className="wr-top"><div className="mark">Loading the Archives…</div></div>
      </div>
    );
  }

  const charCount = party.length;
  const draftedCount = party.filter(c => c.pen_pct > 0).length;

  return (
    <div className="wr-room">
      {/* ============== TOP BAR ============== */}
      <div className="wr-top">
        <div className="mark">
          <Icon name="logo" />
          <span>Archives of Anubis</span>
          <span className="sub">· Writer's Room</span>
        </div>
        <div className="crumbs">
          Volume <span className="v">III</span>
          <span className="sep">·</span>
          Chamber <span className="v">Antechamber</span>
          <span className="sep">·</span>
          Drafted <span className="v">{draftedCount} of {charCount}</span>
        </div>
        <button className="back" type="button">← Field</button>
      </div>

      {/* ============== MAIN ============== */}
      <div className="wr-main">

        {/* ---------- LEFT: ROSTER ---------- */}
        <div className="wr-col">
          <div className="wr-section-head">
            <span className="ttl"><Icon name="inventory" />Party Roster</span>
            <span className="cap">{charCount} on record</span>
          </div>
          <div className="wr-roster">
            <div className="wr-roster-list">
              {party.map((c) => (
                <div
                  key={c.id}
                  className={`wr-char ${c.id === activeId ? 'active' : ''}`}
                  onClick={() => { setActiveId(c.id); setPreview(null); }}
                >
                  <div className="wr-portrait"><Icon name={c.icon} /></div>
                  <div className="wr-char-body">
                    <div className="wr-char-name">{c.name}</div>
                    <div className="wr-char-class">{c.char_class}</div>
                    <div className="wr-char-meta">
                      <span className="pen">PEN {String(c.pen_pct).padStart(2, '0')}%</span>
                      <span>·</span>
                      <span>{c.last_edit}</span>
                    </div>
                  </div>
                </div>
              ))}
            </div>
            <div className="wr-roster-foot">
              <div className="wr-stat-row"><span>VOLUME WORDS</span><span className="v">3,418</span></div>
              <div className="wr-stat-row"><span>DRAFTS SAVED</span><span className="v">07</span></div>
              <div className="wr-stat-row"><span>UNWRITTEN</span><span className="v">{charCount - draftedCount}</span></div>
            </div>
          </div>
        </div>

        {/* ---------- MIDDLE: CODEX ---------- */}
        <div className="wr-col">
          <div className="wr-section-head">
            <span className="ttl"><Icon name="writer" />Character Codex</span>
            <span className="cap">{active ? `Folio ${party.indexOf(active) + 1} of ${charCount}` : 'No subject'}</span>
          </div>
          <div className="wr-codex">
            {!active ? (
              <div className="wr-empty">
                <div className="glyph"><Icon name="writer" /></div>
                <div className="ttl">No subject selected</div>
                <div className="sub">Select a member of the party from the roster on the left to begin their folio.</div>
              </div>
            ) : (
              <>
                <div className="wr-codex-head">
                  <div className="wr-codex-portrait"><Icon name={active.icon} /></div>
                  <div className="wr-codex-titles">
                    <div className="wr-codex-name">{active.name}</div>
                    <div className="wr-codex-class">
                      <span className="pip"></span>{active.char_class} · Antechamber · Folio open
                    </div>
                  </div>
                  <div className="wr-codex-id">
                    <div><span className="label">REG. </span><span className="val">SR-{active.id.slice(0,3).toUpperCase()}-04</span></div>
                    <div><span className="label">PEN </span><span className="val">{active.pen_pct}%</span></div>
                    <div><span className="label">EDIT </span><span className="val">{active.last_edit}</span></div>
                  </div>
                </div>

                <div className="wr-codex-body">
                  {/* Name + Class — read only */}
                  <div className="wr-field">
                    <div className="wr-field-head">
                      <span className="wr-field-label">
                        Designation
                        <span className="rule"></span>
                      </span>
                      <span className="wr-field-hint">Locked — established at character creation</span>
                    </div>
                    <div style={{ display: 'grid', gridTemplateColumns: '2fr 1fr', gap: '10px' }}>
                      <div className="wr-static">{active.name}</div>
                      <div className="wr-static" style={{ color: 'var(--gold)', letterSpacing: '0.22em', textTransform: 'uppercase', fontFamily: 'var(--font-display)', fontSize: 11 }}>
                        {active.char_class}
                      </div>
                    </div>
                  </div>

                  {/* Personality traits */}
                  <div className="wr-field">
                    <div className="wr-field-head">
                      <span className="wr-field-label">
                        Personality
                        <span className="rule"></span>
                      </span>
                      <span className="wr-field-hint">{(active.identity.personality || []).length} traits</span>
                    </div>
                    <div className="wr-chips">
                      {(active.identity.personality || []).map((t, i) => (
                        <span key={i} className="wr-chip">
                          {t}
                          <span className="x" onClick={() => removeTrait(t)}>×</span>
                        </span>
                      ))}
                      <button type="button" className="wr-chip-add">+ trait</button>
                    </div>
                  </div>

                  {/* Appearance */}
                  <div className="wr-field">
                    <div className="wr-field-head">
                      <span className="wr-field-label">
                        Appearance
                        <span className="rule"></span>
                      </span>
                      <span className="wr-field-hint">Body notices first — sensation before emotion</span>
                    </div>
                    <div className="wr-textarea-wrap">
                      <textarea
                        className="wr-textarea"
                        value={active.identity.appearance}
                        onChange={(e) => updateIdentity({ appearance: e.target.value })}
                        placeholder="Slight build. Steel-rimmed spectacles, repaired at the bridge with thread…"
                      />
                    </div>
                  </div>

                  {/* Backstory */}
                  <div className="wr-field">
                    <div className="wr-field-head">
                      <span className="wr-field-label">
                        Backstory
                        <span className="rule"></span>
                      </span>
                      <span className="wr-field-hint">Official-record voice — never name the fear</span>
                    </div>
                    <div className="wr-textarea-wrap">
                      <textarea
                        className="wr-textarea tall"
                        value={active.identity.backstory}
                        onChange={(e) => updateIdentity({ backstory: e.target.value })}
                        placeholder="No explanation has been recorded in the official excavation reports…"
                      />
                    </div>
                  </div>
                </div>

                <div className="wr-codex-foot">
                  <div className={`wr-foot-state ${dirty ? 'dirty' : savedNow ? 'saved' : ''}`}>
                    <span className="dot"></span>
                    {dirty
                      ? 'Unsaved changes — folio dirty'
                      : savedNow
                        ? 'Folio committed to the Archives'
                        : 'Folio synchronised'}
                  </div>
                  <div className="wr-foot-actions">
                    <button type="button" className="wr-btn ghost">Revert</button>
                    <button type="button" className="wr-btn primary" onClick={onSave}>Commit Folio</button>
                  </div>
                </div>
              </>
            )}
          </div>
        </div>

        {/* ---------- RIGHT: LEAD WRITER ---------- */}
        <div className="wr-col">
          <div className="wr-section-head">
            <span className="ttl"><Icon name="judge" />The Council</span>
            <span className="cap">Writer · Online</span>
          </div>
          <div className="wr-writer">
            <div className="wr-writer-head">
              <div className="wr-writer-mark"><Icon name="writer" /></div>
              <div className="wr-writer-titles">
                <div className="role">Lead Writer</div>
                <div className="name">Aurelia, Scribe of the Third Folio</div>
              </div>
              <div className="wr-writer-status"><span className="dot"></span>Online</div>
            </div>

            <div className="wr-writer-body">
              <div className="wr-tone-group">
                <div className="wr-field-head" style={{ margin: 0 }}>
                  <span className="wr-field-label">
                    Tone
                    <span className="rule"></span>
                  </span>
                  <span className="wr-field-hint">Voice the Writer will adopt</span>
                </div>
                <div className="wr-tone-options">
                  {TONES.map(t => (
                    <button
                      key={t.id}
                      type="button"
                      className={`wr-tone ${t.id === tone ? 'active' : ''}`}
                      onClick={() => setTone(t.id)}
                    >
                      <span className="ttl">{t.ttl}</span>
                      <span className="sub">{t.sub}</span>
                    </button>
                  ))}
                </div>
              </div>

              <button
                type="button"
                className={`wr-generate ${thinking ? 'thinking' : ''}`}
                onClick={onGenerate}
                disabled={thinking || !active}
              >
                {thinking ? 'The Writer is composing…' : 'Generate Folio Draft'}
              </button>

              {thinking && (
                <div className="wr-thinking">
                  <span className="glyph">𓂀</span>
                  <span>
                    Consulting the Archives, drafting in <em>{TONES.find(t => t.id === tone).ttl.toLowerCase()}</em> voice<span className="dots"></span>
                  </span>
                </div>
              )}

              {preview && (
                <div className="wr-preview">
                  <div className="wr-preview-head">
                    <span className="ttl">Proposed Folio</span>
                    <span className="tone-pill">{TONES.find(t => t.id === preview.tone).ttl}</span>
                  </div>
                  <div className="wr-preview-body">
                    <div className="wr-preview-block">
                      <div className="k">Personality</div>
                      <div className="v">
                        <div className="traits">
                          {preview.personality.map((t, i) => <span key={i}>{t}</span>)}
                        </div>
                      </div>
                    </div>
                    <div className="wr-preview-block">
                      <div className="k">Appearance</div>
                      <div className="v">{preview.appearance}</div>
                    </div>
                    <div className="wr-preview-block">
                      <div className="k">Backstory</div>
                      <div className="v">{preview.backstory}</div>
                    </div>
                  </div>
                  <div className="wr-preview-foot">
                    <button type="button" className="wr-btn ghost" onClick={() => setPreview(null)}>Discard</button>
                    <button type="button" className="wr-btn primary" onClick={onApply}>Apply to Folio</button>
                  </div>
                </div>
              )}

              {!preview && !thinking && (
                <div className="wr-thinking" style={{ background: 'transparent', borderStyle: 'dashed', color: 'var(--stone-1)' }}>
                  <span className="glyph" style={{ color: 'var(--stone-1)', animation: 'none' }}>𓂀</span>
                  <span>
                    Awaiting direction. Select a tone, then commission a draft. The Writer weighs every line against the lore.
                  </span>
                </div>
              )}
            </div>
          </div>
        </div>
      </div>

      {/* ============== BOTTOM STATUS BAR ============== */}
      <div className="wr-status">
        <div className="left">
          <span className="seg uplink"><span className="dot"></span><span className="lbl">UPLINK</span>&nbsp;<span className="v">COUNCIL · LOCAL</span></span>
          <span className="seg"><span className="dot"></span><span className="lbl">VECTOR STORE</span>&nbsp;<span className="v">14,022 SCROLLS</span></span>
          <span className="seg"><span className="lbl">CRITIC</span>&nbsp;<span className="v">IDLE</span></span>
          <span className="seg"><span className="lbl">JUDGE</span>&nbsp;<span className="v">IDLE</span></span>
        </div>
        <div className="right">
          <span className="seg"><span className="lbl">SESSION</span>&nbsp;<span className="v">01:42:08</span></span>
          <span className="seg"><span className="lbl">FOLIO</span>&nbsp;<span className="v">{active ? active.id.toUpperCase() : 'NONE'}</span></span>
        </div>
      </div>
    </div>
  );
}

const root = ReactDOM.createRoot(document.getElementById('root'));
root.render(<WritersRoom />);
