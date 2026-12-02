export type ToolType = 'draw' | 'erase' | 'fill' | 'pick' | 'line' | 'rect';

interface ToolbarProps {
  tool: ToolType;
  setTool: (t: ToolType) => void;
  clearShapeStart: () => void;
  mirrorX: boolean;
  toggleMirror: () => void;
  showGrid: boolean;
  toggleGrid: () => void;
  canUndo: boolean;
  canRedo: boolean;
  onUndo: () => void;
  onRedo: () => void;
  zoom: number;
  setZoom: (z: number) => void;
}

export function Toolbar({
  tool,
  setTool,
  clearShapeStart,
  mirrorX,
  toggleMirror,
  showGrid,
  toggleGrid,
  canUndo,
  canRedo,
  onUndo,
  onRedo,
  zoom,
  setZoom,
}: ToolbarProps) {
  const selectTool = (t: ToolType) => {
    setTool(t);
    clearShapeStart();
  };

  return (
    <aside className="studio-toolbar">
      <div className="panel-title">Tools</div>
      <button className={`btn ${tool === 'draw' ? 'btn-active' : ''}`} onClick={() => selectTool('draw')}>✏️ Draw</button>
      <button className={`btn ${tool === 'line' ? 'btn-active' : ''}`} onClick={() => selectTool('line')}>╱ Line</button>
      <button className={`btn ${tool === 'rect' ? 'btn-active' : ''}`} onClick={() => selectTool('rect')}>▢ Rect</button>
      <button className={`btn ${tool === 'fill' ? 'btn-active' : ''}`} onClick={() => selectTool('fill')}>🪣 Fill</button>
      <button className={`btn ${tool === 'pick' ? 'btn-active' : ''}`} onClick={() => selectTool('pick')}>💧 Pick</button>
      <button className={`btn ${tool === 'erase' ? 'btn-active' : ''}`} onClick={() => selectTool('erase')}>🧹 Erase</button>
      <button className={`btn ${mirrorX ? 'btn-active' : ''}`} onClick={toggleMirror}>
        🪞 Mirror {mirrorX ? 'ON' : 'OFF'}
      </button>
      <button className={`btn ${showGrid ? 'btn-active' : ''}`} onClick={toggleGrid}>⊞ Grid</button>
      <hr style={{ width: '100%', borderColor: '#262b38' }} />
      <button className="btn" onClick={onUndo} disabled={!canUndo}>↶ Undo</button>
      <button className="btn" onClick={onRedo} disabled={!canRedo}>↷ Redo</button>
      <select className="btn" value={zoom} onChange={(e) => setZoom(Number(e.target.value))}>
        <option value={1}>1x</option>
        <option value={4}>4x</option>
        <option value={8}>8x</option>
        <option value={12}>12x</option>
        <option value={16}>16x</option>
      </select>
    </aside>
  );
}
