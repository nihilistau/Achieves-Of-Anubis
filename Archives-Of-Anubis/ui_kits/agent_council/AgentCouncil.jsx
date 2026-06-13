/* ============================================================
   Archives of Anubis — Agent Council
   2.5D top-down view of the Local LLM Council deliberating.
   Three chambers carved into the pyramid floor; 9 agents
   physically positioned in them; the active speaker pulses gold
   while a journal-italic thought bubble bubbles up.
   ============================================================ */

const { useState, useEffect, useRef } = React;

/* ---- Stage dimensions ----
   Frame 1280×860 minus 320 sidebar / 56 top / 32 status = 960 × 772.
   Positions below assume this exact viewport. ---- */

// Each agent has fixed (x, y) top-left coords on the stage.
const AGENTS = {
  GameMaster: { icon: 'gamemaster', x: 95,  y: 110, chamber: 'engine',   role: 'Engine' },
  Director:   { icon: 'director',   x: 250, y: 110, chamber: 'engine',   role: 'Engine' },
  LoreKeeper: { icon: 'lorekeeper', x: 665, y: 100, chamber: 'archives', role: 'Archive' },
  Writer:     { icon: 'writer',     x: 815, y: 220, chamber: 'archives', role: 'Archive' },
  Proposer:   { icon: 'proposer',   x: 110, y: 570, chamber: 'council',  role: 'Council' },
  Critic:     { icon: 'critic',     x: 260, y: 570, chamber: 'council',  role: 'Council' },
  Judge:      { icon: 'judge',      x: 445, y: 570, chamber: 'council',  role: 'Council' },
  RuleExpert: { icon: 'ruleexpert', x: 615, y: 570, chamber: 'council',  role: 'Council' },
  Arbiter:    { icon: 'arbiter',    x: 770, y: 570, chamber: 'council',  role: 'Council' },
};

const AGENT_NAMES = Object.keys(AGENTS);

/* ---- The deliberation script. Each step is one agent utterance
   in the narrative-pipeline order. The Judge's step also emits
   a Scorecard which updates the telemetry strip. ---- */
const SCRIPT = [
  { agent: 'GameMaster',
    msg: 'The party has entered Antechamber III. Turn 042 begins. No companion roll required.' },
  { agent: 'Director',
    msg: 'Set the scene — the lantern\u2019s flame bends 8 degrees west. The corridor air is 14 degrees colder than the chamber behind.' },
  { agent: 'LoreKeeper',
    msg: 'Cross-referencing Carter, 1923 — plate XIV: "persistent westward draft, no source located within survey radius."' },
  { agent: 'Proposer',
    msg: 'Draft: "The compass needle turned 6 minutes slow. No mechanism has yet been recorded that produces this effect at rest."' },
  { agent: 'Critic',
    msg: '"Slow" is colloquial. Strike. Replace with "lagged its declared bearing by 6 minutes of arc." Tone retained; precision improved.' },
  { agent: 'RuleExpert',
    msg: 'Curse phase II — Stalking. The Custodian is within 4 tiles. Movement check at advantage; the party has the lantern lit.' },
  { agent: 'Judge',
    msg: 'Lore accuracy 0.91. Tone match 0.84. Action clarity 0.78. The line stands. Annotation logged for the Writer.',
    score: { overall: 8.4, tone: 0.84, lore: 0.91, action: 0.78 } },
  { agent: 'Arbiter',
    msg: 'Sealed. Committed to canon at folio entry 2027.' },
  { agent: 'Writer',
    msg: 'Marginal note recorded — the Custodian is to be referred to in field notation only; never in narrator voice.' },
];

const ROLE_ABBREVS = {
  GameMaster: 'GAMEMASTER',
  Director:   'DIRECTOR',
  LoreKeeper: 'LOREKEEPER',
  Writer:     'WRITER',
  Proposer:   'PROPOSER',
  Critic:     'CRITIC',
  Judge:      'JUDGE',
  RuleExpert: 'RULE-EXPERT',
  Arbiter:    'ARBITER',
};

const STEP_MS = 3800;

// ---- Icon loader ----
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

// ---- Helpers ----
function fmtTs(sec) {
  const mm = String(Math.floor(sec / 60)).padStart(2, '0');
  const ss = String(sec % 60).padStart(2, '0');
  return `${mm}:${ss}`;
}

function AgentCouncil() {
  const [ready, setReady] = useState(false);
  const [stepIdx, setStepIdx] = useState(0);
  const [speaker, setSpeaker] = useState(null);
  const [log, setLog] = useState([]);
  const [score, setScore] = useState({ overall: 7.9, tone: 0.81, lore: 0.88, action: 0.74, id: 2026 });
  const [playing, setPlaying] = useState(true);
  const [clock, setClock] = useState(6128); // session seconds
  const [logCounter, setLogCounter] = useState(0);
  const timerRef = useRef(null);
  const tickRef = useRef(null);

  useEffect(() => {
    loadIcons([
      'logo','gamemaster','director','writer','lorekeeper',
      'proposer','critic','judge','ruleexpert','arbiter','scarab','look','judge',
    ]).then(() => setReady(true));
  }, []);

  // Drive the deliberation cycle
  useEffect(() => {
    if (!ready || !playing) return;
    advance();
    timerRef.current = setInterval(advance, STEP_MS);
    return () => clearInterval(timerRef.current);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [ready, playing]);

  // Session clock
  useEffect(() => {
    tickRef.current = setInterval(() => setClock(c => c + 1), 1000);
    return () => clearInterval(tickRef.current);
  }, []);

  const advance = () => {
    setStepIdx((idx) => {
      const step = SCRIPT[idx];
      setSpeaker(step.agent);
      setLogCounter(n => n + 1);
      setLog((prev) => {
        const entry = {
          id: prev.length ? prev[0].id + 1 : 1,
          agent: step.agent,
          msg: step.msg,
          ts: fmtTs(clock + idx * 4),
        };
        return [entry, ...prev].slice(0, 40);
      });
      if (step.score) {
        setScore({
          overall: step.score.overall,
          tone: step.score.tone,
          lore: step.score.lore,
          action: step.score.action,
          id: 2027,
        });
      }
      return (idx + 1) % SCRIPT.length;
    });
  };

  const stepNow = () => { advance(); };
  const togglePlay = () => setPlaying(p => !p);

  if (!ready) {
    return <div className="ac-frame"><div className="ac-top"><div className="mark">Loading the Council…</div></div></div>;
  }

  // Render order — speaking agent last so its bubble sits above others
  const renderOrder = AGENT_NAMES.slice().sort((a, b) => {
    if (a === speaker) return 1;
    if (b === speaker) return -1;
    return 0;
  });

  const currentScript = SCRIPT.find(s => s.agent === speaker);
  const liveBubble = speaker && currentScript ? currentScript.msg : '';

  // Format scorecard bars
  const tonePct  = Math.round(score.tone  * 100);
  const lorePct  = Math.round(score.lore  * 100);
  const actPct   = Math.round(score.action * 100);

  return (
    <div className="ac-frame">
      {/* ========== TOP BAR ========== */}
      <div className="ac-top">
        <div className="mark">
          <Icon name="logo" />
          <span>Archives of Anubis</span>
          <span className="sub">· Agent Council</span>
        </div>
        <div className="crumbs">
          <span className="seg"><span className="lbl">SESSION</span>&nbsp;<span className="v">{fmtTs(clock)}</span></span>
          <span className="seg"><span className="lbl">CYCLE</span>&nbsp;<span className="v">{String(logCounter).padStart(4, '0')}</span></span>
          <span className="seg"><span className="lbl">PHASE</span>&nbsp;<span className="v">II · Stalking</span></span>
          <span className="seg live"><span className="dot"></span>LIVE</span>
        </div>
      </div>

      {/* ========== MAIN ========== */}
      <div className="ac-main">

        {/* ---------- LEFT: TELEMETRY ---------- */}
        <div className="ac-sidebar">
          <div className="ac-sidebar-head">
            <span className="ttl"><Icon name="judge" />Agent Log</span>
            <span className="count">{logCounter} entries · streaming</span>
          </div>

          <div className="ac-log">
            {log.map((e, i) => (
              <div key={e.id} className={`ac-log-entry ${i === 0 ? 'fresh' : ''}`}>
                <div className="meta">
                  <span className="role">{ROLE_ABBREVS[e.agent]}</span>
                  <span className="ts">T+{e.ts}</span>
                </div>
                <div className="msg">{e.msg}</div>
              </div>
            ))}
          </div>

          <div className="ac-telemetry">
            <div className="ac-tel-head">
              <span className="ttl"><Icon name="judge" />Latest Scorecard</span>
              <span className="sub">#{score.id} · EVALUATOR</span>
            </div>

            <div className="ac-scorecard">
              <div className="ac-score-overall">
                <span className="k">Overall</span>
                <span className="v">{score.overall.toFixed(1)}<span className="denom"> / 10</span></span>
              </div>
              <div className={`ac-score-row ${tonePct >= 80 ? 'high' : tonePct < 60 ? 'low' : ''}`}>
                <span className="k">Tone match</span>
                <span className="meter"><span className="fill" style={{ width: `${tonePct}%` }}></span></span>
                <span className="v">{tonePct}</span>
              </div>
              <div className={`ac-score-row ${lorePct >= 80 ? 'high' : lorePct < 60 ? 'low' : ''}`}>
                <span className="k">Lore accuracy</span>
                <span className="meter"><span className="fill" style={{ width: `${lorePct}%` }}></span></span>
                <span className="v">{lorePct}</span>
              </div>
              <div className={`ac-score-row ${actPct >= 80 ? 'high' : actPct < 60 ? 'low' : ''}`}>
                <span className="k">Action clarity</span>
                <span className="meter"><span className="fill" style={{ width: `${actPct}%` }}></span></span>
                <span className="v">{actPct}</span>
              </div>
            </div>
          </div>

          <div className="ac-sidebar-actions">
            <button type="button" className="ac-side-btn" onClick={togglePlay}>
              <span className="glyph">{playing ? '❚❚' : '▶'}</span>
              {playing ? 'PAUSE' : 'RESUME'}
            </button>
            <button type="button" className="ac-side-btn" onClick={stepNow}>
              <span className="glyph">→</span>
              STEP
            </button>
          </div>
        </div>

        {/* ---------- RIGHT: STAGE ---------- */}
        <div className="ac-stage">

          <div className="ac-stage-rune">
            <div><span className="glyph">𓂀</span> CHAMBER OVERLAY</div>
            <div>SCALE 1 : 24</div>
          </div>

          {/* ENGINE / SPEAKEASY */}
          <div className="ac-chamber engine">
            <span className="nw"></span><span className="se"></span>
            <div className="ac-chamber-label">The Speakeasy<span className="sub">· Engine</span></div>
            <div className="ac-chamber-cap"><span>GAMEMASTER · DIRECTOR</span><span className="v">02 active</span></div>
          </div>

          {/* ARCHIVES */}
          <div className="ac-chamber archives">
            <span className="nw"></span><span className="se"></span>
            <div className="ac-chamber-label">The Archives<span className="sub">· Lore</span></div>
            <div className="ac-chamber-cap"><span>14,022 scrolls · 211 plates</span><span className="v">VECTOR · LOCAL</span></div>
          </div>

          {/* COUNCIL */}
          <div className="ac-chamber council">
            <span className="nw"></span><span className="se"></span>
            <div className="ac-chamber-label">High Council<span className="sub">· Logic</span></div>
            <div className="ac-chamber-cap"><span>PROPOSER · CRITIC · JUDGE · RULE-EXPERT · ARBITER</span><span className="v">QUORUM 05 / 05</span></div>
          </div>

          {/* Central altar */}
          <div className="ac-altar">
            <div className="ac-altar-base"><Icon name="scarab" /></div>
            <div className="ac-altar-label">Subject · Folio 2027</div>
          </div>

          {/* Agents */}
          {renderOrder.map((name) => {
            const a = AGENTS[name];
            const talking = name === speaker;
            return (
              <div
                key={name}
                className={`ac-agent ${talking ? 'talking' : ''}`}
                style={{ left: a.x + 'px', top: a.y + 'px' }}
              >
                <div className="ac-bubble">
                  <span className="tail"></span>
                  <span className="role-tag">{ROLE_ABBREVS[name]}</span>
                  {liveBubble}
                </div>
                <div className="ac-agent-disc"><Icon name={a.icon} /></div>
                <div className="ac-agent-plate">{name}</div>
              </div>
            );
          })}
        </div>
      </div>

      {/* ========== BOTTOM STATUS ========== */}
      <div className="ac-status">
        <div className="left">
          <span className="seg uplink"><span className="dot"></span><span className="lbl">UPLINK</span>&nbsp;<span className="v">COUNCIL · LOCAL</span></span>
          <span className="seg"><span className="dot"></span><span className="lbl">MODEL</span>&nbsp;<span className="v">PHI-3 · 7 / 9 IDLE</span></span>
          <span className="seg"><span className="dot"></span><span className="lbl">RAG</span>&nbsp;<span className="v">14,022 SCROLLS</span></span>
          <span className="seg"><span className="lbl">TASKS</span>&nbsp;<span className="v">{playing ? 1 : 0} PENDING</span></span>
        </div>
        <div className="right">
          <span className="seg"><span className="lbl">TURN</span>&nbsp;<span className="v">042</span></span>
          <span className="seg"><span className="lbl">FOLIO</span>&nbsp;<span className="v">#2027</span></span>
          <span className="seg"><span className="lbl">SPEAKING</span>&nbsp;<span className="v">{speaker ? ROLE_ABBREVS[speaker] : '—'}</span></span>
        </div>
      </div>
    </div>
  );
}

const root = ReactDOM.createRoot(document.getElementById('root'));
root.render(<AgentCouncil />);
