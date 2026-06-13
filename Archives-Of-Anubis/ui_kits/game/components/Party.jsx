/* ============================================================
   Party + Inventory
   ============================================================ */

function CharCard({ char, active, onClick }) {
  return (
    <div
      className={"sk-char-card" + (active ? " active" : "")}
      onClick={onClick}
    >
      <div
        className="sk-portrait"
        style={{ color: char.tint, textShadow: `0 0 10px ${char.tint}` }}
      >
        {char.glyph}
      </div>
      <div className="sk-char-info">
        <div className="sk-char-name">
          <span>{char.name}</span>
          <span className="cls">{char.cls}</span>
        </div>
        <div className="sk-bar">
          <div
            className="sk-fill hp"
            style={{ width: (char.hp / char.hpMax) * 100 + "%" }}
          ></div>
        </div>
        <div className="sk-bar">
          <div
            className="sk-fill mana"
            style={{ width: (char.mana / char.manaMax) * 100 + "%" }}
          ></div>
        </div>
        <div className="sk-bar">
          <div
            className="sk-fill food"
            style={{ width: char.food + "%" }}
          ></div>
        </div>
      </div>
    </div>
  );
}

function Party({ party, activeId, onSelect }) {
  return (
    <Panel title="Party">
      {party.map((c) => (
        <CharCard
          key={c.id}
          char={c}
          active={c.id === activeId}
          onClick={() => onSelect(c.id)}
        />
      ))}
    </Panel>
  );
}

function InventoryGrid({ items, onUse }) {
  // 5x4 = 20 slots, filled from items array
  const slots = Array.from({ length: 20 }, (_, i) => items[i] || null);
  return (
    <Panel title="Inventory">
      <div className="sk-inv-grid">
        {slots.map((it, i) => (
          <div
            key={i}
            className="sk-inv-slot"
            onClick={() => it && onUse && onUse(it)}
          >
            {it && (
              <div className="sk-inv-item">
                {it.glyph}
                {it.qty > 1 && <div className="sk-inv-qty">{it.qty}</div>}
              </div>
            )}
          </div>
        ))}
      </div>
    </Panel>
  );
}

Object.assign(window, { CharCard, Party, InventoryGrid });
