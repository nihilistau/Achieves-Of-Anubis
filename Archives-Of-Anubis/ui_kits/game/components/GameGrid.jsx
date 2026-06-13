/* ============================================================
   GameGrid — the 10x10 tomb canvas
   Renders walls, player, enemies, NPCs, exit. Click empty cells
   to move (calls onMove).
   ============================================================ */

function GameGrid({ map, entities, onMove }) {
  const cellW = 36;
  const W = map[0].length;
  const H = map.length;

  return (
    <div className="sk-game-container">
      <div
        className="sk-grid"
        style={{ width: W * cellW, height: H * cellW }}
      >
        {map.map((row, y) =>
          row.map((tile, x) => {
            if (tile !== 1) return null;
            return (
              <div
                key={`w${x}-${y}`}
                className="sk-cell wall"
                style={{ left: x * cellW, top: y * cellW }}
              />
            );
          })
        )}
        {entities.map((e, i) => (
          <div
            key={i}
            className={"sk-cell " + e.type}
            style={{ left: e.x * cellW, top: e.y * cellW }}
            onClick={() => onMove && e.type === "npc" && onMove(e)}
            title={e.name || ""}
          >
            {e.glyph}
          </div>
        ))}
      </div>
      <div
        style={{
          position: "absolute",
          bottom: 6,
          left: 8,
          fontSize: "0.78em",
          color: "#666",
          fontFamily: "var(--font-mono)",
          letterSpacing: "0.1em",
          textTransform: "uppercase",
          zIndex: 30,
        }}
      >
        GRID: {W}×{H} · TURN {entities.find(e => e.type === 'player')?.turn || 0}
      </div>
    </div>
  );
}

window.GameGrid = GameGrid;
