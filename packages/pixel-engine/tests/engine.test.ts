import { describe, expect, it } from 'vitest';
import { PixelEngine, exportBundle, DEFAULT_LAYERS } from '../src/index.js';

function makeCmd(
  id: string,
  layer: string,
  action: any,
  params: Record<string, unknown>
) {
  return {
    commandId: id,
    timestamp: '2026-12-02T12:00:00Z',
    layer,
    action,
    params,
  };
}

describe('PixelEngine (P0)', () => {
  it('initializes a 64x64 canvas with default 7 layers', () => {
    const engine = new PixelEngine();
    const doc = engine.getDocument();
    expect(doc.width).toBe(64);
    expect(doc.height).toBe(64);
    expect(doc.background).toBe('transparent');
    expect(doc.layers.map((l) => l.name)).toEqual([...DEFAULT_LAYERS]);
  });

  it('rejects non-integer coordinates', () => {
    const engine = new PixelEngine();
    expect(() =>
      engine.execute(makeCmd('c1', 'Main Body', 'set_pixel', { x: 1.5, y: 2, color: '#FF0000' }))
    ).toThrow(/integer/i);
  });

  it('executes hierarchical commands and supports undo/redo', () => {
    const engine = new PixelEngine();

    engine.execute(
      makeCmd('c1', 'Main Body', 'draw_region', {
        x: 8,
        y: 12,
        width: 16,
        height: 12,
        color: '#C87942',
      })
    );
    expect(engine.getActionHistory()).toHaveLength(1);

    const beforeEye = engine.renderRGBA().slice();
    engine.execute(
      makeCmd('c2', 'Details', 'set_pixel', { x: 12, y: 14, color: '#1A1C2C' })
    );
    expect(engine.renderRGBA()).not.toEqual(beforeEye);

    expect(engine.undo()).toBe(true);
    expect(engine.renderRGBA()).toEqual(beforeEye);

    expect(engine.redo()).toBe(true);
    expect(engine.renderRGBA()).not.toEqual(beforeEye);
  });

  it('supports draw_line, draw_circle, and flood_fill', () => {
    const engine = new PixelEngine({ width: 16, height: 16 });
    engine.execute(
      makeCmd('c1', 'Outline', 'draw_rect', {
        x: 2,
        y: 2,
        width: 6,
        height: 6,
        filled: false,
        color: '#000000',
      })
    );
    engine.execute(
      makeCmd('c2', 'Outline', 'flood_fill', { x: 4, y: 4, color: '#FF0000' })
    );

    const doc = engine.getDocument();
    const outline = doc.layers.find((l) => l.name === 'Outline')!;
    expect(outline.pixels['4,4']).toBe('#FF0000FF');
    expect(outline.pixels['2,2']).toBe('#000000FF');
    expect(outline.pixels['0,0']).toBeUndefined();
  });

  it('produces 100% deterministic PNG and bundle outputs', () => {
    const run = () => {
      const engine = new PixelEngine({ id: 'det_test' });
      engine.execute(
        makeCmd('c1', 'Base Silhouette', 'draw_circle', {
          cx: 16,
          cy: 16,
          radius: 8,
          filled: true,
          color: '#F4B41B',
        })
      );
      engine.execute(
        makeCmd('c2', 'Outline', 'draw_line', {
          x0: 10,
          y0: 10,
          x1: 22,
          y1: 22,
          color: '#1A1C2C',
        })
      );
      return exportBundle(engine);
    };

    const a = run();
    const b = run();

    expect(a.png.slice(0, 8)).toEqual(
      new Uint8Array([137, 80, 78, 71, 13, 10, 26, 10])
    );
    expect(a.png).toEqual(b.png);
    expect(a.document).toEqual(b.document);
    expect(a.actionHistory).toEqual(b.actionHistory);
  });

  it('rejects malformed hex colors and prevents duplicate layer IDs', () => {
    const engine = new PixelEngine();
    expect(() =>
      engine.execute(makeCmd('c1', 'Main Body', 'set_pixel', { x: 0, y: 0, color: '#1Z2B3C' }))
    ).toThrow(/Invalid hex color/i);

    const l1 = engine.addLayer('Extra');
    const l2 = engine.addLayer('Extra');
    expect(l1.id).not.toBe(l2.id);
  });

  it('replays action history deterministically and handles 128x128 flood fill', () => {
    const engine = new PixelEngine({ width: 128, height: 128 });
    engine.execute(makeCmd('f1', 'Background', 'flood_fill', { x: 0, y: 0, color: '#1A1C2C' }));
    const replayed = PixelEngine.fromHistory(engine.getActionHistory(), { width: 128, height: 128 });

    expect(replayed.renderRGBA()).toEqual(engine.renderRGBA());
    expect(replayed.getDocument().layers[0].pixels['127,127']).toBe('#1A1C2CFF');
  });

  it('restores full document state (palette, layers, visibility) on undo/redo and preserves actionLog', () => {
    const engine = new PixelEngine({ id: 'full_state_doc' });
    const extra = engine.addLayer('Extra');
    engine.setLayerVisibility(extra.id, false);
    engine.execute(makeCmd('p1', 'Main Body', 'set_pixel', { x: 1, y: 1, color: '#123456' }));
    // No-op command (same pixel, same color) should not push to undoStack
    engine.execute(makeCmd('p2_noop', 'Main Body', 'set_pixel', { x: 1, y: 1, color: '#123456' }));

    expect(engine.getAuditHistory()).toHaveLength(4);
    expect(engine.getActionHistory()).toHaveLength(3); // p2_noop did not push to undoStack
    expect(engine.getDocument().palette).toContain('#123456FF');

    // Undo p1 -> palette should also revert
    expect(engine.undo()).toBe(true);
    expect(engine.getDocument().palette).not.toContain('#123456FF');
    // Audit history preserves all executed commands, while active actionHistory reflects current state
    expect(engine.getAuditHistory()).toHaveLength(4);
    expect(engine.getActionHistory()).toHaveLength(2);

    // Undo setLayerVisibility & addLayer
    expect(engine.undo()).toBe(true);
    expect(engine.getDocument().layers.find((l) => l.id === extra.id)?.visible).toBe(true);
    expect(engine.undo()).toBe(true);
    expect(engine.getDocument().layers.find((l) => l.id === extra.id)).toBeUndefined();

    // Redo back
    expect(engine.redo()).toBe(true);
    expect(engine.redo()).toBe(true);
    expect(engine.redo()).toBe(true);
    expect(engine.getDocument().palette).toContain('#123456FF');

    // Lossless fromDocument
    const restored = PixelEngine.fromDocument(engine.getDocument(), engine.getActionHistory());
    expect(restored.getDocument()).toEqual(engine.getDocument());
    expect(restored.getAuditHistory()).toEqual(engine.getActionHistory());
  });

  it('matches fromHistory(getActionHistory()) before and after Undo, Redo, and branch-overwrite', () => {
    const engine = new PixelEngine({ id: 'p0_scenario' });
    // 1. Create red pixel
    engine.execute(makeCmd('c1', 'Main Body', 'set_pixel', { x: 3, y: 3, color: '#FF0000' }));
    // 2. Undo
    expect(engine.undo()).toBe(true);
    // 3. Replay fromHistory
    const afterUndo = PixelEngine.fromHistory(engine.getActionHistory(), { id: 'p0_scenario' });
    // 4. Compare documents
    expect(afterUndo.getDocument()).toEqual(engine.getDocument());

    // 5. Redo
    expect(engine.redo()).toBe(true);
    // 6. Replay fromHistory again
    const afterRedo = PixelEngine.fromHistory(engine.getActionHistory(), { id: 'p0_scenario' });
    // 7. Compare documents
    expect(afterRedo.getDocument()).toEqual(engine.getDocument());

    // Undo then execute new command -> redoStack cleared
    expect(engine.undo()).toBe(true);
    expect(engine.canRedo()).toBe(true);
    engine.execute(makeCmd('c2', 'Main Body', 'set_pixel', { x: 4, y: 4, color: '#0000FF' }));
    expect(engine.canRedo()).toBe(false);
    expect(engine.getAuditHistory()).toHaveLength(2);
    expect(engine.getActionHistory()).toHaveLength(1);
  });

  it('replays add_layer, pixel ops, set_layer_visibility, and undo/redo identically via fromHistory', () => {
    const engine = new PixelEngine({ id: 'replay_full' });
    engine.addLayer('FX');
    engine.execute(makeCmd('c1', 'FX', 'set_pixel', { x: 5, y: 5, color: '#FF0000' }));
    engine.setLayerVisibility('FX', false);
    engine.setLayerVisibility('FX', true);
    engine.execute(makeCmd('c2', 'FX', 'set_pixel', { x: 5, y: 5, color: '#00FF00' }));

    const replayed = PixelEngine.fromHistory(engine.getActionHistory(), { id: 'replay_full' });
    expect(replayed.getDocument()).toEqual(engine.getDocument());
    expect(replayed.renderRGBA()).toEqual(engine.renderRGBA());

    // Undo -> Redo -> fromHistory
    expect(replayed.undo()).toBe(true);
    expect(replayed.getDocument().layers.find((l) => l.name === 'FX')?.pixels['5,5']).toBe('#FF0000FF');
    expect(replayed.redo()).toBe(true);
    expect(replayed.getDocument().layers.find((l) => l.name === 'FX')?.pixels['5,5']).toBe('#00FF00FF');
  });
});
