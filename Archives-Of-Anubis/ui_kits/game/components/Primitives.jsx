/* ============================================================
   Primitives — Panel, Button, AgentStatus, StatusPanel, Hints
   Shared chrome bits used everywhere in the canvas.
   ============================================================ */

function Panel({ title, headerRight, children }) {
  return (
    <div className="sk-panel">
      {title && (
        <div className="sk-panel-header">
          <span>{title}</span>
          {headerRight}
        </div>
      )}
      {children}
    </div>
  );
}

function Button({ variant, children, onClick, style, title }) {
  const cls = "sk-btn" + (variant ? " " + variant : "");
  return (
    <button className={cls} onClick={onClick} style={style} title={title}>
      {children}
    </button>
  );
}

function AgentStatus({ name, state = "ok" }) {
  return (
    <div className="sk-agent-status">
      <span>{name}</span>
      <span className={"sk-dot " + state}></span>
    </div>
  );
}

function StatusReadout({ items }) {
  return (
    <div className="sk-status">
      {items.map((it, i) => (
        <div key={i}>
          {it.k}: <b style={it.color ? { color: it.color } : {}}>{it.v}</b>
        </div>
      ))}
    </div>
  );
}

function Hints({ left, right }) {
  return (
    <div className="sk-hints">
      <span>{left}</span>
      <span>{right}</span>
    </div>
  );
}

Object.assign(window, { Panel, Button, AgentStatus, StatusReadout, Hints });
