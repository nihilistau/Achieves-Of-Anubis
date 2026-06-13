/* ============================================================
   Mobile Field Terminal — single-file React app.
   Loads SVG icons from ../../assets/icons/ at boot.
   ============================================================ */

const { useState, useEffect, useRef } = React;

// --- The map (smaller, mobile-portrait friendly): 7 cols × 9 rows ---
const MAP = [
  [1,1,1,1,1,1,1],
  [1,0,0,0,1,0,1],
  [1,0,1,0,0,0,1],
  [1,0,1,1,1,0,1],
  [1,0,0,0,0,0,1],
  [1,1,1,0,1,0,1],
  [1,0,0,0,1,0,1],
  [1,0,1,0,0,0,1],
  [1,1,1,1,1,1,1],
];

const ENTITIES_BASE = [
  { x: 5, y: 1, kind: 'enemy', icon: 'mummy', name: 'The Custodian' },
  { x: 3, y: 4, kind: 'npc',   icon: 'lorekeeper', name: 'Scribe' },
  { x: 5, y: 7, kind: 'exit',  icon: 'djed' },
];

const NARR_LINES = [
  'No explanation has been recorded in the official excavation reports.',
  'The corridor extends 14.2 meters before terminating in a wall that was not there six minutes ago.',
  'The lantern\u2019s flame bends 8 degrees toward the west wall. Carter\u2019s 1923 notes mark this as \u201cpersistent.\u201d',
  'Three expedition members reported visual disturbances lasting between 2 and 14 minutes.',
  'The smell of ozone intensifies near the eastern alcove. The body notices first.',
];

// --- Icon loader: pull SVG strings once and cache them ---
const iconCache = {};
async function loadIcons(names) {
  await Promise.all(names.map(async (n) => {
    if (iconCache[n]) return;
    const txt = await fetch('../../assets/icons/' + n + '.svg').then(r => r.text());
    iconCache[n] = txt;
  }));
}

function Icon({ name, className, style }) {
  if (!iconCache[name]) return <span className={className} style={style}></span>;
  return (
    <span
      className={className}
      style={style}
      dangerouslySetInnerHTML={{ __html: iconCache[name] }}
    />
  );
}

function MobileTerminal() {
  const [player, setPlayer] = useState({ x: 1, y: 1, turn: 0 });
  const [narrIdx, setNarrIdx] = useState(0);
  const [invOpen, setInvOpen] = useState(false);
  const [tab, setTab] = useState('field');
  const [ready, setReady] = useState(false);

  useEffect(() => {
    loadIcons([
      'logo','scarab','mummy','lorekeeper','djed',
      'lantern','compass','inventory','look','rest',
      'fireball','heal','shield',
    ]).then(() => setReady(true));
  }, []);

  // ----- Movement -----
  const tryMove = (dx, dy) => {
    const nx = player.x + dx, ny = player.y + dy;
    if (MAP[ny] && MAP[ny][nx] === 0) {
      setPlayer({ x: nx, y: ny, turn: player.turn + 1 });
      setNarrIdx((i) => (i + 1) % NARR_LINES.length);
    }
  };

  useEffect(() => {
    const onKey = (e) => {
      if (e.key === 'ArrowUp')    tryMove(0, -1);
      if (e.key === 'ArrowDown')  tryMove(0, 1);
      if (e.key === 'ArrowLeft')  tryMove(-1, 0);
      if (e.key === 'ArrowRight') tryMove(1, 0);
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  });

  if (!ready) return <div className="mobile-frame"><div className="term-header"><span>Loading...</span></div></div>;

  const cellW = 44;
  const cols = MAP[0].length;
  const rows = MAP.length;

  // ----- Center the grid on the player -----
  const fieldW = 420; // matches frame
  const fieldH = 480; // approx (frame 860 - header 36 - dpad 230 - tabs 52 ≈ 542; we pad)
  const offsetX = fieldW / 2 - (player.x + 0.5) * cellW;
  const offsetY = (fieldH * 0.45) - (player.y + 0.5) * cellW;

  const allEntities = [
    ...ENTITIES_BASE,
    { x: player.x, y: player.y, kind: 'player', icon: 'scarab' },
  ];

  return (
    <div className="mobile-frame">
      {/* Top status bar */}
      <div className="term-header">
        <div className="mark">
          <Icon name="logo"/>
          <span>Anubis</span>
        </div>
        <div className="crumbs">L1 · Antechamber · Turn {String(player.turn).padStart(3, '0')}</div>
      </div>

      {/* Field */}
      <div className="field">
        {/* Map grid */}
        <div
          className="cells"
          style={{
            gridTemplateColumns: `repeat(${cols}, ${cellW}px)`,
            gridTemplateRows: `repeat(${rows}, ${cellW}px)`,
            transform: `translate(${offsetX}px, ${offsetY}px)`,
            transition: 'transform 0.25s var(--ease-base)',
            left: 0, top: 0,
          }}
        >
          {MAP.flatMap((row, y) =>
            row.map((tile, x) => (
              <div key={`${x}-${y}`} className={`cell ${tile === 1 ? 'wall' : ''}`}>
                {(() => {
                  const e = allEntities.find((e) => e.x === x && e.y === y);
                  if (!e) return null;
                  return <Icon name={e.icon} className={`tok-${e.kind}`} />;
                })()}
              </div>
            ))
          )}
        </div>

        {/* HUD — party */}
        <div className="hud-party">
          <div className="hud-stat"><span>HP</span><span className="v">72/100</span></div>
          <div className="bar hp"><div className="fill" style={{ width: '72%' }}></div></div>
          <div className="hud-stat"><span>Food</span><span className="v">88/100</span></div>
          <div className="bar food"><div className="fill" style={{ width: '88%' }}></div></div>
          <div className="hud-stat"><span>Oil</span><span className="v">320</span></div>
        </div>

        {/* HUD — phase + turn */}
        <div className="hud-phase">
          <span className="lbl">Phase</span>
          <span className="v">II · Stalking</span>
        </div>

        {/* Narrator strip */}
        <div className="narr">{NARR_LINES[narrIdx]}</div>
      </div>

      {/* D-pad + spells + quick inv */}
      <div className="dpad-area">
        <div className="invs">
          <div className="slot">
            <Icon name="lantern"/>
            <span className="qty">3</span>
          </div>
          <div className="slot">
            <Icon name="heal"/>
            <span className="qty">2</span>
          </div>
        </div>

        <div className="dpad">
          <div className="key empty"></div>
          <div className="key" onClick={() => tryMove(0, -1)}>▲</div>
          <div className="key empty"></div>
          <div className="key" onClick={() => tryMove(-1, 0)}>◀</div>
          <div className="key center"><Icon name="look"/></div>
          <div className="key" onClick={() => tryMove(1, 0)}>▶</div>
          <div className="key empty"></div>
          <div className="key" onClick={() => tryMove(0, 1)}>▼</div>
          <div className="key empty"></div>
        </div>

        <div className="spells">
          <div className="spell">
            <Icon name="fireball"/>
          </div>
          <div className="spell disabled">
            <Icon name="heal"/>
            <span className="cd">3</span>
          </div>
          <div className="spell">
            <Icon name="shield"/>
          </div>
        </div>
      </div>

      {/* Bottom nav */}
      <div className="tabs">
        <div className={`tab ${tab === 'field' ? 'active' : ''}`} onClick={() => { setTab('field'); setInvOpen(false); }}>
          <Icon name="compass"/><span>Field</span>
        </div>
        <div className={`tab ${tab === 'inv' ? 'active' : ''}`} onClick={() => { setTab('inv'); setInvOpen(true); }}>
          <Icon name="inventory"/><span>Pack</span>
        </div>
        <div className={`tab ${tab === 'rest' ? 'active' : ''}`} onClick={() => setTab('rest')}>
          <Icon name="rest"/><span>Rest</span>
        </div>
        <div className={`tab ${tab === 'gm' ? 'active' : ''}`} onClick={() => setTab('gm')}>
          <Icon name="lorekeeper"/><span>Log</span>
        </div>
      </div>

      {/* Inventory overlay */}
      <div className={`inv-overlay ${invOpen ? 'open' : ''}`}>
        <h2>Pack &nbsp;·&nbsp; 8 / 20</h2>
        <div className="inv-grid">
          {[
            { icon: 'lantern', qty: 3 },
            { icon: 'heal', qty: 2 },
            { icon: 'shield', qty: 1 },
            { icon: 'fireball', qty: 1 },
            { icon: 'scarab', qty: 1 },
            { icon: 'compass', qty: 1 },
            { icon: 'lorekeeper', qty: 1 },
            { icon: 'rest', qty: 1 },
            null, null, null, null,
          ].map((it, i) => (
            <div key={i} className="slot">
              {it && <Icon name={it.icon}/>}
              {it && it.qty > 1 && <span className="qty">{it.qty}</span>}
            </div>
          ))}
        </div>
        <div className="inv-close" onClick={() => { setInvOpen(false); setTab('field'); }}>Close</div>
      </div>
    </div>
  );
}

const root = ReactDOM.createRoot(document.getElementById('root'));
root.render(<MobileTerminal />);
