import { useEffect, useRef, useState } from 'react';
import { PixelEngine, exportAnimatedGIF, exportSpriteSheet } from '@pixelmind/pixel-engine';
import lospecData from './lospec_palettes.json';
import { Toolbar, type ToolType } from './components/Toolbar';
import { InspectorPanel } from './components/InspectorPanel';
import './App.css';

const PALETTE_PRESETS: Record<string, string[]> = Object.fromEntries(
  Object.entries(lospecData as Record<string, { title: string; colors: string[] }>).map(
    ([, v]) => [v.title, v.colors]
  )
);
const DEFAULT_PALETTE = PALETTE_PRESETS['Sweetie 16'] ?? Object.values(PALETTE_PRESETS)[0] ?? ['#1A1C2C', '#FFFFFF'];

export function App() {
  const [prompt, setPrompt] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [quantizeImport, setQuantizeImport] = useState(false);

  const [frames, setFrames] = useState<PixelEngine[]>(
    () => [new PixelEngine({ width: 64, height: 64, palette: DEFAULT_PALETTE })]
  );
  const [activeFrameIdx, setActiveFrameIdx] = useState(0);
  const [isPlaying, setIsPlaying] = useState(false);
  const [frameDelayMs, setFrameDelayMs] = useState(150);
  const [onionSkin, setOnionSkin] = useState(false);
  const engine = frames[activeFrameIdx] ?? frames[0];
  const setEngine = (next: PixelEngine) => {
    setFrames((prev) => prev.map((f, idx) => (idx === activeFrameIdx ? next : f)));
  };

  const [, setTick] = useState(0);
  const [zoom, setZoom] = useState(8);
  const [showGrid, setShowGrid] = useState(true);
  const [activeLayer, setActiveLayer] = useState('Details');
  const [activeColor, setActiveColor] = useState('#1A1C2C');
  const [customColor, setCustomColor] = useState('#FF6B6B');
  const [selectedPreset, setSelectedPreset] = useState('Sweetie 16');
  const [userColors, setUserColors] = useState<string[]>([]);
  const [tool, setTool] = useState<ToolType>('draw');
  const [mirrorX, setMirrorX] = useState(false);
  const [isDrawing, setIsDrawing] = useState(false);
  const [shapeStart, setShapeStart] = useState<{ x: number; y: number } | null>(null);
  const canvasRef = useRef<HTMLCanvasElement | null>(null);

  const doc = engine.getDocument();
  const history = engine.getActionHistory();

  const refresh = () => setTick((t) => t + 1);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    const rgba = engine.renderRGBA();
    const imgData = new ImageData(new Uint8ClampedArray(rgba), doc.width, doc.height);

    const offscreen = document.createElement('canvas');
    offscreen.width = doc.width;
    offscreen.height = doc.height;
    offscreen.getContext('2d')!.putImageData(imgData, 0, 0);

    ctx.clearRect(0, 0, canvas.width, canvas.height);
    ctx.imageSmoothingEnabled = false;

    if (onionSkin && !isPlaying && activeFrameIdx > 0) {
      const prevFrame = frames[activeFrameIdx - 1];
      if (prevFrame) {
        const prevRgba = prevFrame.renderRGBA();
        const prevOff = document.createElement('canvas');
        prevOff.width = doc.width;
        prevOff.height = doc.height;
        prevOff.getContext('2d')!.putImageData(new ImageData(new Uint8ClampedArray(prevRgba), doc.width, doc.height), 0, 0);
        ctx.save();
        ctx.globalAlpha = 0.25;
        ctx.drawImage(prevOff, 0, 0, canvas.width, canvas.height);
        ctx.restore();
      }
    }

    ctx.drawImage(offscreen, 0, 0, canvas.width, canvas.height);
  });

  useEffect(() => {
    if (!isPlaying || frames.length <= 1) return;
    const timer = window.setInterval(() => {
      setActiveFrameIdx((idx) => (idx + 1) % frames.length);
    }, frameDelayMs);
    return () => window.clearInterval(timer);
  }, [isPlaying, frames.length, frameDelayMs]);

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      const tag = (e.target as HTMLElement)?.tagName;
      if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT') return;

      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'z') {
        e.preventDefault();
        if (e.shiftKey) engine.redo();
        else engine.undo();
        refresh();
        return;
      }
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'y') {
        e.preventDefault();
        engine.redo();
        refresh();
        return;
      }

      switch (e.key.toLowerCase()) {
        case 'b': setTool('draw'); setShapeStart(null); break;
        case 'l': setTool('line'); setShapeStart(null); break;
        case 'r': setTool('rect'); setShapeStart(null); break;
        case 'g': setTool('fill'); setShapeStart(null); break;
        case 'i': setTool('pick'); setShapeStart(null); break;
        case 'e': setTool('erase'); setShapeStart(null); break;
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [engine]);

  const paintAtEvent = (e: React.MouseEvent<HTMLCanvasElement>) => {
    const rect = e.currentTarget.getBoundingClientRect();
    const x = Math.floor((e.clientX - rect.left) / zoom);
    const y = Math.floor((e.clientY - rect.top) / zoom);
    if (x < 0 || x >= doc.width || y < 0 || y >= doc.height) return;

    if (tool === 'pick') {
      for (let i = doc.layers.length - 1; i >= 0; i--) {
        const l = doc.layers[i];
        if (!l.visible) continue;
        const c = l.pixels[`${x},${y}`];
        if (c) {
          setActiveColor(c.slice(0, 7));
          setTool('draw');
          return;
        }
      }
      return;
    }

    if (tool === 'line' || tool === 'rect') {
      if (!shapeStart) {
        setShapeStart({ x, y });
        return;
      }
      if (tool === 'line') {
        engine.execute({
          commandId: `ui_line_${Date.now()}`,
          timestamp: new Date().toISOString(),
          layer: activeLayer,
          action: 'draw_line',
          params: { x0: shapeStart.x, y0: shapeStart.y, x1: x, y1: y, color: activeColor },
        });
      } else {
        const rx = Math.min(shapeStart.x, x);
        const ry = Math.min(shapeStart.y, y);
        const rw = Math.abs(x - shapeStart.x) + 1;
        const rh = Math.abs(y - shapeStart.y) + 1;
        engine.execute({
          commandId: `ui_rect_${Date.now()}`,
          timestamp: new Date().toISOString(),
          layer: activeLayer,
          action: 'draw_rect',
          params: { x: rx, y: ry, width: rw, height: rh, filled: false, color: activeColor },
        });
      }
      setShapeStart(null);
      refresh();
      return;
    }

    if (tool === 'fill') {
      engine.execute({
        commandId: `ui_fill_${Date.now()}_${x}_${y}`,
        timestamp: new Date().toISOString(),
        layer: activeLayer,
        action: 'flood_fill',
        params: { x, y, color: activeColor },
      });
      refresh();
      return;
    }

    const action = tool === 'draw' ? 'set_pixel' : 'erase_pixel';
    const params = tool === 'draw' ? { x, y, color: activeColor } : { x, y };
    engine.execute({
      commandId: `ui_${Date.now()}_${x}_${y}`,
      timestamp: new Date().toISOString(),
      layer: activeLayer,
      action,
      params,
    });

    if (mirrorX) {
      const mx = doc.width - 1 - x;
      if (mx !== x) {
        engine.execute({
          commandId: `ui_m_${Date.now()}_${mx}_${y}`,
          timestamp: new Date().toISOString(),
          layer: activeLayer,
          action,
          params: tool === 'draw' ? { x: mx, y, color: activeColor } : { x: mx, y },
        });
      }
    }
    refresh();
  };

  const downloadPNG = () => {
    const rgba = engine.renderRGBA();
    const offscreen = document.createElement('canvas');
    offscreen.width = doc.width;
    offscreen.height = doc.height;
    const ctx = offscreen.getContext('2d');
    if (!ctx) return;
    ctx.putImageData(new ImageData(new Uint8ClampedArray(rgba), doc.width, doc.height), 0, 0);
    offscreen.toBlob((blob) => {
      if (!blob) return;
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `${doc.id}.png`;
      a.click();
      URL.revokeObjectURL(url);
    }, 'image/png');
  };

  const handleGenerate = async () => {
    setLoading(true);
    setError(null);
    try {
      const resp = await fetch('http://127.0.0.1:8000/api/generate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ prompt }),
      });
      if (!resp.ok) throw new Error(`Server error: ${resp.status}`);
      const data = await resp.json();
      const docList = Array.isArray(data.frames) && data.frames.length > 0 ? data.frames : [data.document];
      const nextFrames: PixelEngine[] = docList.map((targetDoc: any) => {
        const docW = Number(targetDoc?.width ?? 64);
        const docH = Number(targetDoc?.height ?? 64);
        const eng = new PixelEngine({ width: docW, height: docH, palette: DEFAULT_PALETTE });
        for (const layer of targetDoc?.layers ?? []) {
          for (const [key, color] of Object.entries(layer.pixels ?? {})) {
            const [x, y] = key.split(',').map(Number);
            eng.execute({
              commandId: `ai_${Date.now()}_${x}_${y}`,
              timestamp: new Date().toISOString(),
              layer: layer.name,
              action: 'set_pixel',
              params: { x, y, color: String(color) },
            });
          }
        }
        return eng;
      });
      setFrames(nextFrames);
      setActiveFrameIdx(0);
      refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to connect to AI Orchestrator (127.0.0.1:8000)');
    } finally {
      setLoading(false);
    }
  };

  const handleImportImage = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const img = new Image();
    img.onload = () => {
      const w = doc.width;
      const h = doc.height;
      const off = document.createElement('canvas');
      off.width = w;
      off.height = h;
      const ctx = off.getContext('2d');
      if (!ctx) return;
      ctx.imageSmoothingEnabled = true;
      ctx.imageSmoothingQuality = 'high';
      ctx.drawImage(img, 0, 0, w, h);
      const data = ctx.getImageData(0, 0, w, h).data;
      let palette = doc.palette;
      let nearestHex = (r: number, g: number, b: number) =>
        `#${r.toString(16).padStart(2, '0')}${g.toString(16).padStart(2, '0')}${b.toString(16).padStart(2, '0')}`.toUpperCase();

      if (quantizeImport) {
        const buckets = new Map<string, { r: number; g: number; b: number; count: number }>();
        for (let i = 0; i < data.length; i += 4) {
          if (data[i + 3] < 128) continue;
          const key = `${(data[i] >> 4) << 4},${(data[i + 1] >> 4) << 4},${(data[i + 2] >> 4) << 4}`;
          const prev = buckets.get(key);
          if (prev) {
            prev.r += data[i]; prev.g += data[i + 1]; prev.b += data[i + 2]; prev.count += 1;
          } else {
            buckets.set(key, { r: data[i], g: data[i + 1], b: data[i + 2], count: 1 });
          }
        }
        const top24 = Array.from(buckets.values()).sort((a, b) => b.count - a.count).slice(0, 24).map((b) => {
          const r = Math.round(b.r / b.count);
          const g = Math.round(b.g / b.count);
          const bl = Math.round(b.b / b.count);
          return { hex: `#${r.toString(16).padStart(2, '0')}${g.toString(16).padStart(2, '0')}${bl.toString(16).padStart(2, '0')}`.toUpperCase(), r, g, b: bl };
        });
        if (top24.length > 0) {
          palette = top24.map((p) => p.hex);
          nearestHex = (r, g, b) => {
            let best = top24[0].hex;
            let minD = Infinity;
            for (const p of top24) {
              const d = (r - p.r) ** 2 + (g - p.g) ** 2 + (b - p.b) ** 2;
              if (d < minD) { minD = d; best = p.hex; }
            }
            return best;
          };
        }
      }

      const nextEngine = new PixelEngine({ width: w, height: h, palette });
      for (let y = 0; y < h; y++) {
        for (let x = 0; x < w; x++) {
          const i = (y * w + x) * 4;
          if (data[i + 3] < 128) continue;
          const hex = nearestHex(data[i], data[i + 1], data[i + 2]);
          nextEngine.execute({
            commandId: `img_${Date.now()}_${x}_${y}`,
            timestamp: new Date().toISOString(),
            layer: 'Main Body',
            action: 'set_pixel',
            params: { x, y, color: hex },
          });
        }
      }
      setEngine(nextEngine);
      setError(null);
      refresh();
      URL.revokeObjectURL(img.src);
    };
    img.src = URL.createObjectURL(file);
    e.target.value = '';
  };

  const handleImportJSON = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => {
      try {
        const parsed = JSON.parse(String(reader.result));
        const docList = Array.isArray(parsed.frames) && parsed.frames.length > 0
          ? parsed.frames
          : [parsed.document ?? parsed];
        const nextFrames: PixelEngine[] = docList.map((targetDoc: any) => {
          const w = Number(targetDoc.width ?? 64);
          const h = Number(targetDoc.height ?? 64);
          const eng = new PixelEngine({
            width: w,
            height: h,
            palette: targetDoc.palette ?? DEFAULT_PALETTE,
          });
          for (const layer of targetDoc.layers ?? []) {
            for (const [key, color] of Object.entries(layer.pixels ?? {})) {
              const [x, y] = key.split(',').map(Number);
              eng.execute({
                commandId: `import_${Date.now()}_${x}_${y}`,
                timestamp: new Date().toISOString(),
                layer: layer.name,
                action: 'set_pixel',
                params: { x, y, color: String(color) },
              });
            }
          }
          return eng;
        });
        setFrames(nextFrames);
        setActiveFrameIdx(0);
        setError(null);
        refresh();
      } catch {
        setError('Invalid PixelDocument JSON file');
      }
    };
    reader.readAsText(file);
    e.target.value = '';
  };

  const downloadGIF = () => {
    const gifBytes = exportAnimatedGIF(frames, frameDelayMs);
    const blob = new Blob([new Uint8Array(gifBytes)], { type: 'image/gif' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${doc.id}.gif`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const downloadSpriteSheet = () => {
    if (frames.length === 0) return;
    const fw = doc.width;
    const fh = doc.height;
    const offscreen = document.createElement('canvas');
    offscreen.width = fw * frames.length;
    offscreen.height = fh;
    const ctx = offscreen.getContext('2d');
    if (!ctx) return;

    for (let f = 0; f < frames.length; f++) {
      const rgba = frames[f].renderRGBA();
      ctx.putImageData(new ImageData(new Uint8ClampedArray(rgba), fw, fh), f * fw, 0);
    }

    offscreen.toBlob((blob) => {
      if (!blob) return;
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `${doc.id}_sheet.png`;
      a.click();
      URL.revokeObjectURL(url);
    }, 'image/png');
  };

  const downloadJSON = () => {
    const payload = frames.length > 1
      ? { frames: frames.map((f) => f.getDocument()), actionHistories: frames.map((f) => f.getActionHistory()) }
      : { document: doc, actionHistory: history };
    const blob = new Blob([JSON.stringify(payload, null, 2)], {
      type: 'application/json',
    });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${doc.id}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="studio-root">
      <header className="studio-header">
        <div className="studio-brand">🎨 PixelMind AI ({doc.width}×{doc.height})</div>
        <div className="studio-prompt">
          <input
            value={prompt}
            onChange={(e) => setPrompt(e.target.value)}
            placeholder="Describe pixel art (e.g. 64x64 orange lion)"
          />
          <button className="btn btn-primary" onClick={handleGenerate} disabled={loading}>
            {loading ? '⏳ Generating...' : '✨ Generate'}
          </button>
        </div>
        <div className="studio-actions">
          <label style={{ display: 'flex', alignItems: 'center', gap: 4, fontSize: 12, color: '#94a3b8', cursor: 'pointer' }}>
            <input
              type="checkbox"
              checked={quantizeImport}
              onChange={(e) => setQuantizeImport(e.target.checked)}
            />
            24c
          </label>
          <label className="btn">
            🖼️ Import Image
            <input type="file" accept="image/*" onChange={handleImportImage} style={{ display: 'none' }} />
          </label>
          <label className="btn">
            📂 Import JSON
            <input type="file" accept=".json" onChange={handleImportJSON} style={{ display: 'none' }} />
          </label>
          <button className="btn" onClick={downloadPNG}>🖼️ PNG</button>
          <button className="btn" onClick={downloadGIF}>🎞️ GIF</button>
          <button className="btn" onClick={downloadSpriteSheet}>🧩 Sheet</button>
          <button className="btn" onClick={downloadJSON}>💾 JSON</button>
        </div>
      </header>

      {error && (
        <div style={{ background: '#7f1d1d', color: '#fecaca', padding: '6px 16px', fontSize: 12 }}>
          {error}
        </div>
      )}

      <div className="studio-body">
        <Toolbar
          tool={tool}
          setTool={setTool}
          clearShapeStart={() => setShapeStart(null)}
          mirrorX={mirrorX}
          toggleMirror={() => setMirrorX((m) => !m)}
          showGrid={showGrid}
          toggleGrid={() => setShowGrid((g) => !g)}
          canUndo={engine.canUndo()}
          canRedo={engine.canRedo()}
          onUndo={() => { engine.undo(); refresh(); }}
          onRedo={() => { engine.redo(); refresh(); }}
          zoom={zoom}
          setZoom={setZoom}
        />

        <main className="studio-center">
          <canvas
            ref={canvasRef}
            width={doc.width * zoom}
            height={doc.height * zoom}
            onMouseDown={(e) => {
              if (tool === 'draw' || tool === 'erase') setIsDrawing(true);
              paintAtEvent(e);
            }}
            onMouseMove={(e) => { if (isDrawing) paintAtEvent(e); }}
            onMouseUp={() => setIsDrawing(false)}
            onMouseLeave={() => setIsDrawing(false)}
            style={{
              border: '1px solid #334155',
              boxShadow: '0 10px 30px rgba(0,0,0,0.5)',
              background: showGrid
                ? 'repeating-conic-gradient(#ffffff 0% 25%, #dcdcdc 0% 50%) 50% / 16px 16px'
                : '#ffffff',
              cursor: 'crosshair',
            }}
          />

          <div className="studio-timeline">
            <span style={{ fontSize: 12, fontWeight: 700, color: '#94a3b8' }}>🎞️ Frames ({frames.length})</span>
            {frames.map((_, idx) => (
              <button
                key={idx}
                className={`btn ${idx === activeFrameIdx ? 'btn-active' : ''}`}
                onClick={() => setActiveFrameIdx(idx)}
              >
                #{idx + 1}
              </button>
            ))}
            <button
              className="btn"
              onClick={() => {
                const next = new PixelEngine({ width: doc.width, height: doc.height, palette: doc.palette });
                setFrames((prev) => [...prev, next]);
                setActiveFrameIdx(frames.length);
              }}
            >
              ➕ Frame
            </button>
            <button
              className="btn"
              onClick={() => {
                const clone = new PixelEngine({ width: doc.width, height: doc.height, palette: doc.palette });
                for (const layer of doc.layers) {
                  for (const [key, color] of Object.entries(layer.pixels)) {
                    const [x, y] = key.split(',').map(Number);
                    clone.execute({
                      commandId: `dup_${Date.now()}_${x}_${y}`,
                      timestamp: new Date().toISOString(),
                      layer: layer.name,
                      action: 'set_pixel',
                      params: { x, y, color },
                    });
                  }
                }
                setFrames((prev) => [...prev, clone]);
                setActiveFrameIdx(frames.length);
              }}
            >
              📋 Duplicate
            </button>
            <button
              className={`btn ${isPlaying ? 'btn-active' : ''}`}
              onClick={() => setIsPlaying((p) => !p)}
              disabled={frames.length <= 1}
            >
              {isPlaying ? '⏸ Stop' : '▶ Play'}
            </button>
            <select
              className="btn"
              value={frameDelayMs}
              onChange={(e) => setFrameDelayMs(Number(e.target.value))}
              title="Animation Speed"
            >
              <option value={80}>Fast (80ms)</option>
              <option value={150}>Normal (150ms)</option>
              <option value={250}>Slow (250ms)</option>
              <option value={400}>400ms</option>
            </select>
            <button
              className={`btn ${onionSkin ? 'btn-active' : ''}`}
              onClick={() => setOnionSkin((o) => !o)}
            >
              🧅 Onion
            </button>
            <button
              className="btn"
              disabled={frames.length <= 1}
              onClick={() => {
                setFrames((prev) => prev.filter((_, i) => i !== activeFrameIdx));
                setActiveFrameIdx((idx) => Math.max(0, idx - 1));
              }}
            >
              🗑️ Del
            </button>
          </div>
        </main>

        <InspectorPanel
          presets={PALETTE_PRESETS}
          selectedPreset={selectedPreset}
          onSelectPreset={(name) => {
            setSelectedPreset(name);
            const colors = PALETTE_PRESETS[name] ?? DEFAULT_PALETTE;
            setActiveColor(colors[0]);
            refresh();
          }}
          customColor={customColor}
          setCustomColor={setCustomColor}
          onAddCustomColor={() => {
            const norm = engine.addPaletteColor(customColor);
            setUserColors((prev) => (prev.includes(norm) ? prev : [...prev, norm]));
            setActiveColor(norm);
            refresh();
          }}
          userColors={userColors}
          activeColor={activeColor}
          setActiveColor={setActiveColor}
          layers={doc.layers}
          activeLayer={activeLayer}
          setActiveLayer={setActiveLayer}
          onToggleLayer={(id, visible) => {
            engine.setLayerVisibility(id, visible);
            refresh();
          }}
          history={history}
          onClearHistory={() => {
            while (engine.canUndo()) engine.undo();
            refresh();
          }}
          onRemoveHistoryItem={(idx) => {
            const nextHistory = history.filter((_, i) => i !== idx);
            const rebuilt = new PixelEngine({ width: doc.width, height: doc.height, palette: doc.palette });
            for (const c of nextHistory) rebuilt.execute(c);
            setEngine(rebuilt);
            refresh();
          }}
        />
      </div>
    </div>
  );
}

export default App;
