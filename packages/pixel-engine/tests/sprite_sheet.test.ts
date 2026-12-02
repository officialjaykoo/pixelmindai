import { describe, expect, it } from 'vitest';
import { PixelEngine, exportSpriteSheet, exportAnimatedGIF } from '../src/index.js';

describe('SpriteSheet Exporter (P5)', () => {
  it('combines multiple 32x32 frames into a horizontal sprite sheet PNG', () => {
    const f1 = new PixelEngine({ width: 32, height: 32 });
    f1.execute({
      commandId: 'f1_c1',
      timestamp: '2026-12-02T12:00:00Z',
      layer: 'Main Body',
      action: 'set_pixel',
      params: { x: 0, y: 0, color: '#FF0000' },
    });

    const f2 = new PixelEngine({ width: 32, height: 32 });
    f2.execute({
      commandId: 'f2_c1',
      timestamp: '2026-12-02T12:00:00Z',
      layer: 'Main Body',
      action: 'set_pixel',
      params: { x: 1, y: 0, color: '#00FF00' },
    });

    const sheet = exportSpriteSheet([f1, f2]);
    expect(sheet.width).toBe(64);
    expect(sheet.height).toBe(32);
    expect(sheet.frameWidth).toBe(32);
    expect(sheet.frameHeight).toBe(32);
    expect(sheet.frameCount).toBe(2);
    expect(sheet.png.slice(0, 8)).toEqual(
      new Uint8Array([137, 80, 78, 71, 13, 10, 26, 10])
    );

    const gif = exportAnimatedGIF([f1, f2], 120);
    expect(String.fromCharCode(...gif.slice(0, 6))).toBe('GIF89a');
    expect(gif[gif.length - 1]).toBe(0x3b);
  });

  it('quantizes GIF frames cleanly for 16, 64, 254, 255, 256, and 1000 colors', () => {
    for (const colorCount of [16, 64, 254, 255, 256, 1000]) {
      const frame = new PixelEngine({ width: 32, height: 32 });
      for (let i = 0; i < colorCount; i++) {
        const x = i % 32;
        const y = Math.floor(i / 32) % 32;
        const r = (i * 37) % 256;
        const g = (i * 73) % 256;
        const b = (i * 113) % 256;
        const hex = `#${r.toString(16).padStart(2, '0')}${g.toString(16).padStart(2, '0')}${b.toString(16).padStart(2, '0')}`;
        frame.execute({
          commandId: `c_${i}`,
          timestamp: '2026-12-02T12:00:00Z',
          layer: 'Main Body',
          action: 'set_pixel',
          params: { x, y, color: hex },
        });
      }
      const gif = exportAnimatedGIF([frame], 100);
      expect(String.fromCharCode(...gif.slice(0, 6))).toBe('GIF89a');
      expect(gif[gif.length - 1]).toBe(0x3b);
    }
  });
});
