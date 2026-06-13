/* ============================================================
   AgenticCanvas — the full desktop game shell
   Wires together sidebars, grid, log, command line.
   ============================================================ */

const { useState, useEffect, useRef } = React;

// ----- Seed data -----
const seedMap = [
  [1,1,1,1,1,1,1,1,1,1],
  [1,0,0,0,1,0,0,0,0,1],
  [1,0,1,0,1,0,1,1,0,1],
  [1,0,1,0,0,0,0,1,0,1],
  [1,0,1,1,1,0,1,1,0,1],
  [1,0,0,0,1,0,0,0,0,1],
  [1,1,1,0,1,1,1,1,0,1],
  [1,0,0,0,0,0,0,0,0,1],
  [1,0,1,1,1,1,1,1,0,1],
  [1,1,1,1,1,1,1,1,1,1],
];

const seedParty = [
  { id: "h", name: "Hargreaves", cls: "Fighter", glyph: "⚔", tint: "#ffd633",
    hp: 72, hpMax: 100, mana: 18, manaMax: 50, food: 80 },
  { id: "a", name: "Lady Ashbury", cls: "Mage", glyph: "✦", tint: "#00ffcc",
    hp: 55, hpMax: 80, mana: 41, manaMax: 60, food: 62 },
  { id: "c", name: "Carter", cls: "Rogue", glyph: "✣", tint: "#ce9178",
    hp: 88, hpMax: 90, mana: 0,  manaMax: 0,  food: 91 },
];

const seedItems = [
  { glyph: "🗡", qty: 1, name: "Rusty Machete" },
  { glyph: "🏹", qty: 1, name: "Revolver" },
  { glyph: "🛢", qty: 3, name: "Oil Flask" },
  { glyph: "🧪", qty: 2, name: "Small Potion" },
  { glyph: "📜", qty: 1, name: "Hargreaves' Journal" },
  { glyph: "🍞", qty: 4, name: "Dry Rations" },
  { glyph: "💧", qty: 2, name: "Canteen" },
  { glyph: "💎", qty: 1, name: "Amber Shard" },
];

// ----- Narrator stub: cycles canned Scientific-Horror lines -----
const NARR = [
  { kind: "nar", text: "“The corridor extends 14.2 meters before terminating in a wall that was not there six minutes ago.”" },
  { kind: "gm",  prefix: "GameMaster", text: "The lantern's flame bends 8 degrees toward the west wall." },
  { kind: "nar", text: "“Three expedition members reported visual disturbances lasting between 2 and 14 minutes. No physiological cause was identified.”" },
  { kind: "gm",  prefix: "GameMaster", text: "Carter's compass needle has begun to rotate freely. Magnetic interference is documented in this sub-level." },
  { kind: "nar", text: "“The smell of ozone intensifies near the eastern alcove. No source has been recorded in the official excavation reports.”" },
  { kind: "err", text: "[!] Curse Phase advances: WHISPERS → STALKING." },
];

function AgenticCanvas() {
  const [player, setPlayer] = useState({ x: 1, y: 1, type: "player", glyph: "@", turn: 0 });
  const [activeChar, setActiveChar] = useState("h");
  const [cmd, setCmd] = useState("");
  const [logs, setLogs] = useState([
    { kind: "sys", text: "[t+00:00] System initialized. Council online." },
    { kind: "gm",  prefix: "GameMaster", text: "You enter the antechamber. The air is dry, tasting of dust and ozone." },
    { kind: "nar", text: "“No explanation has been recorded in the official excavation reports.”" },
  ]);
  const narrIdx = useRef(0);
  const logRef = useRef(null);

  const entities = [
    player,
    { x: 7, y: 2, type: "enemy", glyph: "M", name: "The Custodian" },
    { x: 5, y: 5, type: "enemy", glyph: "S", name: "Shadow" },
    { x: 3, y: 7, type: "npc",   glyph: "𓀀", name: "Wandering Scribe" },
    { x: 8, y: 8, type: "exit",  glyph: "𓊽" },
  ];

  useEffect(() => {
    if (logRef.current) logRef.current.scrollTop = logRef.current.scrollHeight;
  }, [logs]);

  const pushLog = (entry) => setLogs((l) => [...l, entry]);

  const advanceNarrator = () => {
    const next = NARR[narrIdx.current % NARR.length];
    narrIdx.current++;
    pushLog(next);
  };

  const tryMove = (dx, dy) => {
    const nx = player.x + dx, ny = player.y + dy;
    if (seedMap[ny] && seedMap[ny][nx] === 0) {
      setPlayer((p) => ({ ...p, x: nx, y: ny, turn: p.turn + 1 }));
      advanceNarrator();
    } else {
      pushLog({ kind: "sys", text: "[blocked] A wall stands where you intended to step." });
    }
  };

  const handleCmd = (raw) => {
    const c = (raw || "").toLowerCase().trim();
    if (!c) return;
    pushLog({ kind: "sys", text: "> " + c });
    if (c === "north" || c === "n") tryMove(0, -1);
    else if (c === "south" || c === "s") tryMove(0, 1);
    else if (c === "east"  || c === "e") tryMove(1, 0);
    else if (c === "west"  || c === "w") tryMove(-1, 0);
    else if (c === "look")              advanceNarrator();
    else if (c.startsWith("cast"))      pushLog({ kind: "gm", prefix: "GameMaster", text: "You weave the sign. " + c.split(" ").slice(1).join(" ") + " takes hold." });
    else if (c === "/help")             pushLog({ kind: "sys", text: "Commands: north, south, east, west, look, cast <spell>, /reset" });
    else                                pushLog({ kind: "err", text: "[?] Command not recognised: " + c });
  };

  useEffect(() => {
    const onKey = (e) => {
      if (document.activeElement && document.activeElement.tagName === "INPUT") return;
      if (e.key === "ArrowUp")    tryMove(0, -1);
      if (e.key === "ArrowDown")  tryMove(0, 1);
      if (e.key === "ArrowLeft")  tryMove(-1, 0);
      if (e.key === "ArrowRight") tryMove(1, 0);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  });

  const tools = [
    { icon: "🔥", title: "Fireball (10 mana)",  onClick: () => handleCmd("cast fireball") },
    { icon: "❤️", title: "Heal (8 mana)",       onClick: () => handleCmd("cast heal") },
    { icon: "🛡️", title: "Shield (15 mana)",    onClick: () => handleCmd("cast shield") },
    { icon: "🎒", title: "Inventory",           onClick: () => pushLog({ kind: "sys", text: "Quick inventory: see right sidebar." }) },
    { icon: "👁",  title: "Look",               onClick: () => handleCmd("look") },
    { icon: "💤", title: "Rest",                onClick: () => pushLog({ kind: "gm", prefix: "GameMaster", text: "You rest. Eight hours pass without incident — that you remember." }) },
    { icon: "⚙️", title: "Command Centre",      onClick: () => pushLog({ kind: "sys", text: "Command Centre is an external window in production." }), accent: true },
  ];

  return (
    <>
      {/* LEFT — Controls */}
      <div className="sk-sidebar-left">
        <Panel title="System Uplink">
          <AgentStatus name="GameMaster"   state="ok" />
          <AgentStatus name="Director"     state="ok" />
          <AgentStatus name="Lore Database" state="ok" />
          <AgentStatus name="Beast (LLM)"   state="err" />
          <div style={{ marginTop: 8, display: "flex", gap: 5 }}>
            <Button style={{ flex: 1 }} onClick={() => pushLog({ kind: "sys", text: "Paused." })}>Pause</Button>
            <Button style={{ flex: 1 }} onClick={() => pushLog({ kind: "sys", text: "State saved." })}>Save</Button>
            <Button style={{ flex: 1 }} onClick={() => pushLog({ kind: "sys", text: "State loaded." })}>Load</Button>
          </div>
          <div style={{ marginTop: 5 }}>
            <Button variant="danger" style={{ width: "100%" }} onClick={() => location.reload()}>
              Reset Game
            </Button>
          </div>
        </Panel>

        <Panel title="Visualizer">
          <input type="text" className="sk-input" placeholder="Describe artifact..." style={{ marginBottom: 6 }}/>
          <Button style={{ width: "100%" }}>Generate</Button>
        </Panel>

        <ManualOverride onCmd={handleCmd} />

        <StatusReadout items={[
          { k: "COUNCIL", v: "Active",     color: "var(--highlight)" },
          { k: "WRITERS", v: "Idle",       color: "var(--accent)" },
          { k: "TASKS",   v: "0 Pending" },
          { k: "CURSE",   v: "Phase 1 · Whispers", color: "var(--accent-deep)" },
        ]}/>

        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 5 }}>
          <Button variant="uplink">Admin Panel</Button>
          <Button variant="accent">Writer's Room</Button>
        </div>
      </div>

      {/* MAIN — Grid + Log + Input */}
      <div className="sk-main">
        <GameGrid map={seedMap} entities={entities} onMove={() => {}}/>

        <LogPanel entries={logs}/>

        <Toolbar tools={tools}/>
        <CommandInput
          value={cmd}
          onChange={setCmd}
          onSend={() => { handleCmd(cmd); setCmd(""); }}
        />
      </div>

      {/* RIGHT — Party + Inventory */}
      <div className="sk-sidebar-right">
        <Party party={seedParty} activeId={activeChar} onSelect={setActiveChar}/>
        <InventoryGrid items={seedItems} onUse={(it) => pushLog({ kind: "gm", prefix: "GameMaster", text: `You handle the ${it.name}.` })}/>
      </div>
    </>
  );
}

window.AgenticCanvas = AgenticCanvas;

const root = ReactDOM.createRoot(document.getElementById("root"));
root.render(<AgenticCanvas />);
