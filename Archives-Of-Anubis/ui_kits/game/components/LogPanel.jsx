/* ============================================================
   Log Panel — the GameMaster transcript stream
   Variants: sys, gm, nar (journal serif), err
   ============================================================ */

function LogPanel({ entries }) {
  return (
    <div className="sk-log">
      {entries.map((e, i) => (
        <div key={i} className={"sk-log-entry " + (e.kind || "sys")}>
          {e.prefix && <b style={{ color: 'var(--accent-deep)' }}>{e.prefix} </b>}
          {e.text}
        </div>
      ))}
    </div>
  );
}

window.LogPanel = LogPanel;
