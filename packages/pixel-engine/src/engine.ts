import {
  assertIntCoord,
  bresenhamLine,
  coordKey,
  midpointCircle,
  normalizeHexColor,
  parseHexColor,
} from './buffer.js';
import {
  DEFAULT_LAYERS,
  HexColor,
  HistoryEntry,
  Layer,
  PixelCommand,
  PixelDelta,
  PixelDocument,
  Point,
  RGBA,
} from './types.js';

export interface PixelEngineOptions {
  id?: string;
  width?: number;
  height?: number;
  background?: 'transparent' | HexColor;
  palette?: HexColor[];
  layers?: string[];
}

export class PixelEngine {
  private doc: PixelDocument;
  private undoStack: Array<{ command?: PixelCommand; snapshotBefore: PixelDocument }> = [];
  private redoStack: Array<{ command?: PixelCommand; snapshotAfter: PixelDocument }> = [];
  private actionLog: PixelCommand[] = [];
  private nextLayerSeq = 0;

  constructor(options: PixelEngineOptions = {}) {
    const width = options.width ?? 64;
    const height = options.height ?? 64;
    assertIntCoord(width, 'width');
    assertIntCoord(height, 'height');
    if (width <= 0 || height <= 0) {
      throw new Error(`Canvas dimensions must be positive, got ${width}x${height}`);
    }

    const layerNames = options.layers ?? [...DEFAULT_LAYERS];
    if (layerNames.length === 0) {
      throw new Error('At least one layer is required');
    }

    const layers: Layer[] = layerNames.map((name) => ({
      id: `layer_${this.nextLayerSeq++}_${name.toLowerCase().replace(/[^a-z0-9]+/g, '_')}`,
      name,
      visible: true,
      opacity: 1.0,
      pixels: {},
    }));

    this.doc = {
      version: '1.0',
      id: options.id ?? `doc_${Date.now()}`,
      width,
      height,
      background:
        options.background && options.background !== 'transparent'
          ? normalizeHexColor(options.background)
          : 'transparent',
      palette: (options.palette ?? []).map(normalizeHexColor),
      layers,
      activeLayerId: layers[0].id,
    };
  }

  getDocument(): PixelDocument {
    return structuredClone(this.doc);
  }

  /**
   * Returns active commands that reproduce the current document state (for fromHistory).
   */
  getActionHistory(): PixelCommand[] {
    return this.undoStack
      .map((entry) => entry.command)
      .filter((cmd): cmd is PixelCommand => cmd !== undefined)
      .map((cmd) => structuredClone(cmd));
  }

  /**
   * Returns full append-only audit log of all executed commands (including undone ones).
   */
  getAuditHistory(): PixelCommand[] {
    return structuredClone(this.actionLog);
  }

  static fromDocument(doc: PixelDocument, actionHistory: PixelCommand[] = []): PixelEngine {
    const engine = new PixelEngine({ width: doc.width, height: doc.height });
    engine.doc = structuredClone(doc);
    engine.nextLayerSeq = doc.layers.length;
    engine.actionLog = structuredClone(actionHistory);
    return engine;
  }

  canUndo(): boolean {
    return this.undoStack.length > 0;
  }

  canRedo(): boolean {
    return this.redoStack.length > 0;
  }

  addPaletteColor(color: HexColor): HexColor {
    const norm = normalizeHexColor(color);
    if (!this.doc.palette.includes(norm)) {
      this.doc.palette.push(norm);
    }
    return norm;
  }

  resolveLayer(layerRef: string): Layer {
    const layer = this.doc.layers.find((l) => l.id === layerRef || l.name === layerRef);
    if (!layer) {
      throw new Error(`Layer not found: ${layerRef}`);
    }
    return layer;
  }

  addLayer(name: string): Layer {
    const cmd: PixelCommand = {
      commandId: `meta_add_layer_${this.actionLog.length}`,
      timestamp: new Date().toISOString(),
      layer: name,
      action: 'add_layer',
      params: { name },
    };
    this.execute(cmd);
    return this.doc.layers[this.doc.layers.length - 1];
  }

  static fromHistory(commands: PixelCommand[], options: PixelEngineOptions = {}): PixelEngine {
    const engine = new PixelEngine(options);
    for (const cmd of commands) {
      engine.execute(cmd);
    }
    return engine;
  }

  setLayerVisibility(layerRef: string, visible: boolean): void {
    const cmd: PixelCommand = {
      commandId: `meta_vis_${this.actionLog.length}`,
      timestamp: new Date().toISOString(),
      layer: layerRef,
      action: 'set_layer_visibility',
      params: { visible },
    };
    this.execute(cmd);
  }

  private inBounds(x: number, y: number): boolean {
    return x >= 0 && x < this.doc.width && y >= 0 && y < this.doc.height;
  }

  private applyPixel(
    layer: Layer,
    x: number,
    y: number,
    color: HexColor | null,
    deltas: PixelDelta[]
  ): void {
    assertIntCoord(x, 'x');
    assertIntCoord(y, 'y');
    if (!this.inBounds(x, y)) return;

    const key = coordKey(x, y);
    const prevColor = layer.pixels[key] ?? null;
    const nextColor = color ? normalizeHexColor(color) : null;

    if (prevColor === nextColor) return;

    if (nextColor === null) {
      delete layer.pixels[key];
    } else {
      layer.pixels[key] = nextColor;
      this.addPaletteColor(nextColor);
    }

    deltas.push({ layerId: layer.id, x, y, prevColor, nextColor });
  }

  execute(command: PixelCommand): PixelDelta[] {
    const snapshotBefore = structuredClone(this.doc);
    const deltas: PixelDelta[] = [];
    const p = command.params;

    if (command.action === 'add_layer') {
      const name = String(p.name ?? command.layer);
      const layer: Layer = {
        id: `layer_${this.nextLayerSeq++}_${name.toLowerCase().replace(/[^a-z0-9]+/g, '_')}`,
        name,
        visible: true,
        opacity: 1.0,
        pixels: {},
      };
      this.doc.layers.push(layer);
      const cmdCopy = structuredClone(command);
      this.actionLog.push(cmdCopy);
      this.undoStack.push({ command: cmdCopy, snapshotBefore });
      this.redoStack = [];
      return deltas;
    }

    if (command.action === 'set_layer_visibility') {
      const layer = this.resolveLayer(command.layer);
      const visible = Boolean(p.visible);
      if (layer.visible !== visible) {
        layer.visible = visible;
        const cmdCopy = structuredClone(command);
        this.actionLog.push(cmdCopy);
        this.undoStack.push({ command: cmdCopy, snapshotBefore });
        this.redoStack = [];
      } else {
        this.actionLog.push(structuredClone(command));
      }
      return deltas;
    }

    const layer = this.resolveLayer(command.layer);

    switch (command.action) {
      case 'set_pixel': {
        this.applyPixel(layer, Number(p.x), Number(p.y), String(p.color), deltas);
        break;
      }
      case 'erase_pixel': {
        this.applyPixel(layer, Number(p.x), Number(p.y), null, deltas);
        break;
      }
      case 'draw_line': {
        const pts = bresenhamLine(Number(p.x0), Number(p.y0), Number(p.x1), Number(p.y1));
        const color = String(p.color);
        for (const pt of pts) {
          this.applyPixel(layer, pt.x, pt.y, color, deltas);
        }
        break;
      }
      case 'draw_stroke': {
        const points = p.points as Point[];
        if (!Array.isArray(points) || points.length === 0) {
          throw new Error('draw_stroke requires a non-empty points array');
        }
        const color = String(p.color);
        for (let i = 0; i < points.length; i++) {
          if (i === 0) {
            this.applyPixel(layer, points[0].x, points[0].y, color, deltas);
          } else {
            const seg = bresenhamLine(points[i - 1].x, points[i - 1].y, points[i].x, points[i].y);
            for (const pt of seg) {
              this.applyPixel(layer, pt.x, pt.y, color, deltas);
            }
          }
        }
        break;
      }
      case 'draw_rect':
      case 'draw_region': {
        const x = assertIntCoord(Number(p.x), 'x');
        const y = assertIntCoord(Number(p.y), 'y');
        const width = assertIntCoord(Number(p.width), 'width');
        const height = assertIntCoord(Number(p.height), 'height');
        const filled = command.action === 'draw_region' ? true : Boolean(p.filled ?? true);
        const color = String(p.color);

        for (let dy = 0; dy < height; dy++) {
          for (let dx = 0; dx < width; dx++) {
            const isEdge = dx === 0 || dy === 0 || dx === width - 1 || dy === height - 1;
            if (filled || isEdge) {
              this.applyPixel(layer, x + dx, y + dy, color, deltas);
            }
          }
        }
        break;
      }
      case 'draw_circle': {
        const pts = midpointCircle(
          Number(p.cx),
          Number(p.cy),
          Number(p.radius),
          Boolean(p.filled ?? false)
        );
        const color = String(p.color);
        for (const pt of pts) {
          this.applyPixel(layer, pt.x, pt.y, color, deltas);
        }
        break;
      }
      case 'flood_fill': {
        const startX = assertIntCoord(Number(p.x), 'x');
        const startY = assertIntCoord(Number(p.y), 'y');
        if (!this.inBounds(startX, startY)) break;
        const fillColor = normalizeHexColor(String(p.color));
        const targetColor = layer.pixels[coordKey(startX, startY)] ?? null;
        if (targetColor === fillColor) break;

        const queue: Point[] = [{ x: startX, y: startY }];
        const visited = new Set<string>();
        let head = 0;
        while (head < queue.length) {
          const { x, y } = queue[head++];
          const key = coordKey(x, y);
          if (visited.has(key) || !this.inBounds(x, y)) continue;
          visited.add(key);

          const current = layer.pixels[key] ?? null;
          if (current !== targetColor) continue;

          this.applyPixel(layer, x, y, fillColor, deltas);
          queue.push({ x: x + 1, y }, { x: x - 1, y }, { x, y: y + 1 }, { x, y: y - 1 });
        }
        break;
      }
      default:
        throw new Error(`Unsupported command action: ${String(command.action)}`);
    }

    const cmdCopy = structuredClone(command);
    this.actionLog.push(cmdCopy);
    if (deltas.length > 0) {
      this.undoStack.push({ command: cmdCopy, snapshotBefore });
      this.redoStack = [];
    }
    return deltas;
  }

  undo(): boolean {
    const entry = this.undoStack.pop();
    if (!entry) return false;
    const snapshotAfter = structuredClone(this.doc);
    this.doc = entry.snapshotBefore;
    this.redoStack.push({ command: entry.command, snapshotAfter });
    return true;
  }

  redo(): boolean {
    const entry = this.redoStack.pop();
    if (!entry) return false;
    const snapshotBefore = structuredClone(this.doc);
    this.doc = entry.snapshotAfter;
    this.undoStack.push({ command: entry.command, snapshotBefore });
    return true;
  }

  /**
   * Flatten all visible layers into a deterministic RGBA Uint8Array (width * height * 4).
   */
  renderRGBA(): Uint8Array {
    const { width, height, background, layers } = this.doc;
    const buffer = new Uint8Array(width * height * 4);

    if (background !== 'transparent') {
      const bg = parseHexColor(background);
      for (let i = 0; i < width * height; i++) {
        buffer[i * 4] = bg.r;
        buffer[i * 4 + 1] = bg.g;
        buffer[i * 4 + 2] = bg.b;
        buffer[i * 4 + 3] = bg.a;
      }
    }

    for (const layer of layers) {
      if (!layer.visible || layer.opacity <= 0) continue;
      for (const [key, hex] of Object.entries(layer.pixels)) {
        const [xs, ys] = key.split(',');
        const x = Number(xs);
        const y = Number(ys);
        if (!this.inBounds(x, y)) continue;

        const fg = parseHexColor(hex);
        const srcA = (fg.a / 255) * layer.opacity;
        if (srcA <= 0) continue;

        const idx = (y * width + x) * 4;
        const dstR = buffer[idx];
        const dstG = buffer[idx + 1];
        const dstB = buffer[idx + 2];
        const dstA = buffer[idx + 3] / 255;

        const outA = srcA + dstA * (1 - srcA);
        if (outA === 0) continue;

        buffer[idx] = Math.round((fg.r * srcA + dstR * dstA * (1 - srcA)) / outA);
        buffer[idx + 1] = Math.round((fg.g * srcA + dstG * dstA * (1 - srcA)) / outA);
        buffer[idx + 2] = Math.round((fg.b * srcA + dstB * dstA * (1 - srcA)) / outA);
        buffer[idx + 3] = Math.round(outA * 255);
      }
    }

    return buffer;
  }
}
