import { HexColor, Point, RGBA } from './types.js';

/**
 * Parse a hex color (#RGB, #RRGGBB, #RRGGBBAA) into RGBA components.
 * Normalizes all valid hex colors to #RRGGBBAA uppercase.
 */
export function parseHexColor(hex: string): RGBA {
  const clean = hex.trim();
  if (!/^#([0-9a-fA-F]{3}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})$/.test(clean)) {
    throw new Error(`Invalid hex color: ${hex}`);
  }
  const raw = clean.slice(1);
  if (raw.length === 3) {
    const r = parseInt(raw[0] + raw[0], 16);
    const g = parseInt(raw[1] + raw[1], 16);
    const b = parseInt(raw[2] + raw[2], 16);
    return validateRGBA({ r, g, b, a: 255 }, hex);
  }
  if (raw.length === 6) {
    const r = parseInt(raw.slice(0, 2), 16);
    const g = parseInt(raw.slice(2, 4), 16);
    const b = parseInt(raw.slice(4, 6), 16);
    return validateRGBA({ r, g, b, a: 255 }, hex);
  }
  if (raw.length === 8) {
    const r = parseInt(raw.slice(0, 2), 16);
    const g = parseInt(raw.slice(2, 4), 16);
    const b = parseInt(raw.slice(4, 6), 16);
    const a = parseInt(raw.slice(6, 8), 16);
    return validateRGBA({ r, g, b, a }, hex);
  }
  throw new Error(`Invalid hex color length: ${hex}`);
}

function validateRGBA(rgba: RGBA, original: string): RGBA {
  if (
    Number.isNaN(rgba.r) ||
    Number.isNaN(rgba.g) ||
    Number.isNaN(rgba.b) ||
    Number.isNaN(rgba.a)
  ) {
    throw new Error(`Invalid hex color digits: ${original}`);
  }
  return rgba;
}

export function formatHexColor(rgba: RGBA): HexColor {
  const toHex = (n: number) =>
    Math.max(0, Math.min(255, Math.round(n)))
      .toString(16)
      .padStart(2, '0')
      .toUpperCase();
  return `#${toHex(rgba.r)}${toHex(rgba.g)}${toHex(rgba.b)}${toHex(rgba.a)}`;
}

export function normalizeHexColor(hex: string): HexColor {
  return formatHexColor(parseHexColor(hex));
}

export function assertIntCoord(value: number, name: string): number {
  if (!Number.isInteger(value)) {
    throw new Error(`Coordinate "${name}" must be an integer, got ${value}`);
  }
  return value;
}

export function coordKey(x: number, y: number): string {
  return `${x},${y}`;
}

/**
 * Deterministic Bresenham line algorithm (integer coordinates, no anti-aliasing).
 */
export function bresenhamLine(x0: number, y0: number, x1: number, y1: number): Point[] {
  assertIntCoord(x0, 'x0');
  assertIntCoord(y0, 'y0');
  assertIntCoord(x1, 'x1');
  assertIntCoord(y1, 'y1');

  const points: Point[] = [];
  let cx = x0;
  let cy = y0;
  const dx = Math.abs(x1 - x0);
  const dy = Math.abs(y1 - y0);
  const sx = x0 < x1 ? 1 : -1;
  const sy = y0 < y1 ? 1 : -1;
  let err = dx - dy;

  while (true) {
    points.push({ x: cx, y: cy });
    if (cx === x1 && cy === y1) break;
    const e2 = 2 * err;
    if (e2 > -dy) {
      err -= dy;
      cx += sx;
    }
    if (e2 < dx) {
      err += dx;
      cy += sy;
    }
  }
  return points;
}

/**
 * Deterministic midpoint circle algorithm (integer coordinates, no anti-aliasing).
 */
export function midpointCircle(cx: number, cy: number, radius: number, filled = false): Point[] {
  assertIntCoord(cx, 'cx');
  assertIntCoord(cy, 'cy');
  assertIntCoord(radius, 'radius');
  if (radius < 0) throw new Error(`Radius must be >= 0, got ${radius}`);

  const seen = new Set<string>();
  const points: Point[] = [];
  const add = (x: number, y: number) => {
    const key = coordKey(x, y);
    if (!seen.has(key)) {
      seen.add(key);
      points.push({ x, y });
    }
  };

  if (filled) {
    const r2 = radius * radius;
    for (let dy = -radius; dy <= radius; dy++) {
      for (let dx = -radius; dx <= radius; dx++) {
        if (dx * dx + dy * dy <= r2) {
          add(cx + dx, cy + dy);
        }
      }
    }
    return points;
  }

  let x = radius;
  let y = 0;
  let err = 1 - x;

  while (x >= y) {
    add(cx + x, cy + y);
    add(cx + y, cy + x);
    add(cx - y, cy + x);
    add(cx - x, cy + y);
    add(cx - x, cy - y);
    add(cx - y, cy - x);
    add(cx + y, cy - x);
    add(cx + x, cy - y);
    y++;
    if (err < 0) {
      err += 2 * y + 1;
    } else {
      x--;
      err += 2 * (y - x) + 1;
    }
  }
  return points;
}
