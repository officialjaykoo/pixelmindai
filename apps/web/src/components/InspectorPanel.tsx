import type { Layer, PixelCommand } from '@pixelmind/pixel-engine';

interface InspectorPanelProps {
  presets: Record<string, string[]>;
  selectedPreset: string;
  onSelectPreset: (name: string) => void;
  customColor: string;
  setCustomColor: (c: string) => void;
  onAddCustomColor: () => void;
  userColors: string[];
  activeColor: string;
  setActiveColor: (c: string) => void;
  layers: Layer[];
  activeLayer: string;
  setActiveLayer: (name: string) => void;
  onToggleLayer: (id: string, visible: boolean) => void;
  history: PixelCommand[];
  onClearHistory: () => void;
  onRemoveHistoryItem: (idx: number) => void;
}

export function InspectorPanel({
  presets,
  selectedPreset,
  onSelectPreset,
  customColor,
  setCustomColor,
  onAddCustomColor,
  userColors,
  activeColor,
  setActiveColor,
  layers,
  activeLayer,
  setActiveLayer,
  onToggleLayer,
  history,
  onClearHistory,
  onRemoveHistoryItem,
}: InspectorPanelProps) {
  const presetColors = presets[selectedPreset] ?? [];

  return (
    <aside className="studio-inspector">
      <section>
        <div className="panel-title">🎨 Palette</div>
        <select
          className="btn"
          value={selectedPreset}
          onChange={(e) => onSelectPreset(e.target.value)}
          style={{ width: '100%', marginBottom: 8 }}
        >
          {Object.keys(presets).map((name) => (
            <option key={name} value={name}>{name}</option>
          ))}
        </select>
        <div style={{ display: 'flex', gap: 6, alignItems: 'center', marginBottom: 8 }}>
          <input
            type="color"
            value={customColor}
            onChange={(e) => setCustomColor(e.target.value.toUpperCase())}
            style={{ width: 32, height: 26, padding: 0, border: 'none', cursor: 'pointer', background: 'transparent' }}
          />
          <button className="btn" style={{ flex: 1 }} onClick={onAddCustomColor}>
            + Add Color
          </button>
        </div>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(8, 1fr)', gap: 4, marginBottom: 10 }}>
          {presetColors.map((c) => (
            <button
              key={c}
              onClick={() => setActiveColor(c)}
              style={{
                height: 24,
                background: c,
                borderRadius: 4,
                border: activeColor === c ? '2px solid #ffffff' : '1px solid #2e3446',
                cursor: 'pointer',
              }}
              title={c}
            />
          ))}
        </div>
        {userColors.length > 0 && (
          <>
            <hr style={{ width: '100%', borderColor: '#262b38', margin: '8px 0' }} />
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(8, 1fr)', gap: 4 }}>
              {userColors.map((c) => (
                <button
                  key={`custom_${c}`}
                  onClick={() => setActiveColor(c)}
                  style={{
                    height: 24,
                    background: c,
                    borderRadius: 4,
                    border: activeColor === c ? '2px solid #ffffff' : '1px solid #60a5fa',
                    cursor: 'pointer',
                  }}
                  title={`Custom: ${c}`}
                />
              ))}
            </div>
          </>
        )}
      </section>

      <section>
        <div className="panel-title">📑 Layers</div>
        <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
          {layers.map((l) => (
            <div key={l.id} style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
              <input
                type="checkbox"
                checked={l.visible}
                onChange={(e) => onToggleLayer(l.id, e.target.checked)}
              />
              <button
                className={`btn ${activeLayer === l.name ? 'btn-active' : ''}`}
                onClick={() => setActiveLayer(l.name)}
                style={{ flex: 1, textAlign: 'left' }}
              >
                {l.name}
              </button>
            </div>
          ))}
        </div>
      </section>

      <section>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 8 }}>
          <div className="panel-title" style={{ margin: 0 }}>📜 History ({history.length})</div>
          {history.length > 0 && (
            <button
              className="btn"
              style={{ padding: '2px 6px', fontSize: 11 }}
              onClick={onClearHistory}
              title="Clear all actions (Undo all)"
            >
              ×
            </button>
          )}
        </div>
        <div style={{ maxHeight: 150, overflowY: 'auto', fontSize: 11, background: '#0f1117', padding: 8, borderRadius: 6, border: '1px solid #262b38' }}>
          {history.length === 0 ? (
            <span style={{ color: '#64748b' }}>No actions yet</span>
          ) : (
            history.slice(-50).map((cmd, idx) => {
              const realIdx = Math.max(0, history.length - 50) + idx;
              return (
              <div
                key={`${cmd.commandId}_${realIdx}`}
                style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '2px 0' }}
              >
                <span>[{cmd.layer}] {cmd.action}</span>
                <button
                  onClick={() => onRemoveHistoryItem(realIdx)}
                  style={{ background: 'transparent', border: 'none', color: '#94a3b8', cursor: 'pointer', fontSize: 12, padding: '0 4px' }}
                  title="Remove this action"
                >
                  ×
                </button>
              </div>
              );
            })
          )}
        </div>
      </section>
    </aside>
  );
}
