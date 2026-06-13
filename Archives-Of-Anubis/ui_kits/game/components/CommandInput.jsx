/* ============================================================
   Command Input — toolbar of spell hotkeys + text input + send
   ============================================================ */

function Toolbar({ tools }) {
  return (
    <div className="sk-toolbar">
      {tools.map((t, i) => (
        <div
          key={i}
          className={"sk-tool" + (t.accent ? " accent" : "")}
          onClick={t.onClick}
          title={t.title}
          style={t.style}
        >
          {t.icon}
        </div>
      ))}
    </div>
  );
}

function CommandInput({ value, onChange, onSend, placeholder }) {
  return (
    <div style={{ marginTop: 12 }}>
      <input
        type="text"
        className="sk-input cmd"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        onKeyDown={(e) => e.key === "Enter" && onSend()}
        placeholder={placeholder || "Enter command... (Try /help)"}
      />
      <Hints
        left={<>Type <b>/help</b> for commands</>}
        right={
          <button
            onClick={onSend}
            className="sk-btn"
            style={{ padding: "2px 10px", fontSize: "0.78em" }}
          >
            SEND
          </button>
        }
      />
    </div>
  );
}

function ManualOverride({ onCmd }) {
  return (
    <Panel title="Manual Override">
      <div className="sk-dpad-mini">
        <div className="empty"></div>
        <Button onClick={() => onCmd("north")}>▲</Button>
        <div className="empty"></div>
        <Button onClick={() => onCmd("west")}>◀</Button>
        <Button onClick={() => onCmd("look")}>👁</Button>
        <Button onClick={() => onCmd("east")}>▶</Button>
        <div className="empty"></div>
        <Button onClick={() => onCmd("south")}>▼</Button>
        <div className="empty"></div>
      </div>
    </Panel>
  );
}

Object.assign(window, { Toolbar, CommandInput, ManualOverride });
