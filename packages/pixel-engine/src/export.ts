import { PixelEngine } from './engine.js';
import { PixelCommand, PixelDocument } from './types.js';

export interface PixelExportBundle {
  png: Uint8Array;
  document: PixelDocument;
  actionHistory: PixelCommand[];
}

export interface SpriteSheetResult {
  png: Uint8Array;
  width: number;
  height: number;
  frameWidth: number;
  frameHeight: number;
  frameCount: number;
}

const CRC_TABLE = (() => {
  const table = new Uint32Array(256);
  for (let n = 0; n < 256; n++) {
    let c = n;
    for (let k = 0; k < 8; k++) {
      c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1;
    }
    table[n] = c >>> 0;
  }
  return table;
})();

function crc32(buf: Uint8Array): number {
  let c = 0xffffffff;
  for (let i = 0; i < buf.length; i++) {
    c = CRC_TABLE[(c ^ buf[i]) & 0xff] ^ (c >>> 8);
  }
  return (c ^ 0xffffffff) >>> 0;
}

function makeChunk(type: string, data: Uint8Array): Uint8Array {
  const len = data.length;
  const chunk = new Uint8Array(12 + len);
  const view = new DataView(chunk.buffer);
  view.setUint32(0, len, false);
  for (let i = 0; i < 4; i++) {
    chunk[4 + i] = type.charCodeAt(i);
  }
  chunk.set(data, 8);
  const crc = crc32(chunk.subarray(4, 8 + len));
  view.setUint32(8 + len, crc, false);
  return chunk;
}

function adler32(data: Uint8Array): number {
  let a = 1;
  let b = 0;
  for (let i = 0; i < data.length; i++) {
    a = (a + data[i]) % 65521;
    b = (b + a) % 65521;
  }
  return ((b << 16) | a) >>> 0;
}

/**
 * Pure JS/TS zlib stored-block wrapper (works identically in Browser & Node.js without node:zlib).
 */
function zlibStore(data: Uint8Array): Uint8Array {
  const maxBlock = 65535;
  const numBlocks = Math.max(1, Math.ceil(data.length / maxBlock));
  const out = new Uint8Array(2 + data.length + numBlocks * 5 + 4);
  out[0] = 0x78;
  out[1] = 0x01;
  let offset = 2;
  let pos = 0;

  for (let b = 0; b < numBlocks; b++) {
    const len = Math.min(maxBlock, data.length - pos);
    const isLast = b === numBlocks - 1 ? 1 : 0;
    out[offset++] = isLast;
    out[offset++] = len & 0xff;
    out[offset++] = (len >>> 8) & 0xff;
    const nlen = ~len & 0xffff;
    out[offset++] = nlen & 0xff;
    out[offset++] = (nlen >>> 8) & 0xff;
    out.set(data.subarray(pos, pos + len), offset);
    offset += len;
    pos += len;
  }

  const adler = adler32(data);
  out[offset++] = (adler >>> 24) & 0xff;
  out[offset++] = (adler >>> 16) & 0xff;
  out[offset++] = (adler >>> 8) & 0xff;
  out[offset++] = adler & 0xff;
  return out;
}

/**
 * Deterministically encode an RGBA buffer (width * height * 4) into a PNG Uint8Array.
 */
export function encodePNG(width: number, height: number, rgba: Uint8Array): Uint8Array {
  if (rgba.length !== width * height * 4) {
    throw new Error(`Invalid RGBA buffer length: expected ${width * height * 4}, got ${rgba.length}`);
  }

  const signature = new Uint8Array([137, 80, 78, 71, 13, 10, 26, 10]);

  const ihdr = new Uint8Array(13);
  const ihdrView = new DataView(ihdr.buffer);
  ihdrView.setUint32(0, width, false);
  ihdrView.setUint32(4, height, false);
  ihdr[8] = 8; // bit depth
  ihdr[9] = 6; // color type: RGBA
  ihdr[10] = 0; // compression
  ihdr[11] = 0; // filter
  ihdr[12] = 0; // interlace

  const stride = width * 4;
  const raw = new Uint8Array(height * (1 + stride));
  for (let y = 0; y < height; y++) {
    const rowStart = y * (1 + stride);
    raw[rowStart] = 0; // filter type: None
    raw.set(rgba.subarray(y * stride, (y + 1) * stride), rowStart + 1);
  }

  const compressed = zlibStore(raw);
  const ihdrChunk = makeChunk('IHDR', ihdr);
  const idatChunk = makeChunk('IDAT', compressed);
  const iendChunk = makeChunk('IEND', new Uint8Array(0));

  const out = new Uint8Array(
    signature.length + ihdrChunk.length + idatChunk.length + iendChunk.length
  );
  let offset = 0;
  out.set(signature, offset);
  offset += signature.length;
  out.set(ihdrChunk, offset);
  offset += ihdrChunk.length;
  out.set(idatChunk, offset);
  offset += idatChunk.length;
  out.set(iendChunk, offset);

  return out;
}

/**
 * Export the 3 required artifacts: PNG, Pixel Document, and Action History.
 */
export function exportBundle(engine: PixelEngine): PixelExportBundle {
  const document = engine.getDocument();
  const rgba = engine.renderRGBA();
  const png = encodePNG(document.width, document.height, rgba);
  const actionHistory = engine.getActionHistory();
  return { png, document, actionHistory };
}

/**
 * P5: Combine multiple PixelEngine frames horizontally into a single sprite sheet PNG.
 */
export function exportSpriteSheet(frames: PixelEngine[]): SpriteSheetResult {
  if (frames.length === 0) {
    throw new Error('At least one frame is required to export a sprite sheet');
  }
  const firstDoc = frames[0].getDocument();
  const frameWidth = firstDoc.width;
  const frameHeight = firstDoc.height;
  const totalWidth = frameWidth * frames.length;
  const combined = new Uint8Array(totalWidth * frameHeight * 4);

  for (let f = 0; f < frames.length; f++) {
    const doc = frames[f].getDocument();
    if (doc.width !== frameWidth || doc.height !== frameHeight) {
      throw new Error(`All frames must have identical dimensions (${frameWidth}x${frameHeight})`);
    }
    const rgba = frames[f].renderRGBA();
    for (let y = 0; y < frameHeight; y++) {
      const srcStart = y * frameWidth * 4;
      const srcEnd = srcStart + frameWidth * 4;
      const dstStart = (y * totalWidth + f * frameWidth) * 4;
      combined.set(rgba.subarray(srcStart, srcEnd), dstStart);
    }
  }

  return {
    png: encodePNG(totalWidth, frameHeight, combined),
    width: totalWidth,
    height: frameHeight,
    frameWidth,
    frameHeight,
    frameCount: frames.length,
  };
}

/**
 * Encode multiple PixelEngine frames into a looping GIF89a Uint8Array (pure TS, browser & Node compatible).
 */
export function exportAnimatedGIF(frames: PixelEngine[], delayMs = 150): Uint8Array {
  if (frames.length === 0) {
    throw new Error('At least one frame is required to export an animated GIF');
  }
  const firstDoc = frames[0].getDocument();
  const width = firstDoc.width;
  const height = firstDoc.height;
  const delayCs = Math.max(2, Math.round(delayMs / 10));

  const bytes: number[] = [];
  const pushStr = (s: string) => {
    for (let i = 0; i < s.length; i++) bytes.push(s.charCodeAt(i));
  };
  const pushU16 = (v: number) => {
    bytes.push(v & 0xff, (v >>> 8) & 0xff);
  };

  // Header + Logical Screen Descriptor (no global color table)
  pushStr('GIF89a');
  pushU16(width);
  pushU16(height);
  bytes.push(0x00, 0x00, 0x00);

  // Netscape 2.0 Application Extension for infinite looping
  bytes.push(0x21, 0xff, 0x0b);
  pushStr('NETSCAPE2.0');
  bytes.push(0x03, 0x01, 0x00, 0x00, 0x00);

  for (const frame of frames) {
    const doc = frame.getDocument();
    if (doc.width !== width || doc.height !== height) {
      throw new Error(`All frames must have identical dimensions (${width}x${height})`);
    }
    const rgba = frame.renderRGBA();

    // Build local color table (index 0 = transparent, 1..255 = quantized colors)
    const colorCounts = new Map<string, { r: number; g: number; b: number; count: number }>();
    for (let i = 0; i < width * height; i++) {
      if (rgba[i * 4 + 3] < 128) continue;
      const r = rgba[i * 4];
      const g = rgba[i * 4 + 1];
      const b = rgba[i * 4 + 2];
      const key = `${r},${g},${b}`;
      const prev = colorCounts.get(key);
      if (prev) prev.count += 1;
      else colorCounts.set(key, { r, g, b, count: 1 });
    }

    const sortedColors = Array.from(colorCounts.values())
      .sort((a, b) => b.count - a.count)
      .slice(0, 255);

    const colorMap = new Map<string, number>();
    const palette: number[] = [0, 0, 0]; // index 0 = transparent
    for (let idx = 0; idx < sortedColors.length; idx++) {
      const c = sortedColors[idx];
      colorMap.set(`${c.r},${c.g},${c.b}`, idx + 1);
      palette.push(c.r, c.g, c.b);
    }

    const indices = new Uint8Array(width * height);
    for (let i = 0; i < width * height; i++) {
      if (rgba[i * 4 + 3] < 128) {
        indices[i] = 0;
        continue;
      }
      const r = rgba[i * 4];
      const g = rgba[i * 4 + 1];
      const b = rgba[i * 4 + 2];
      const key = `${r},${g},${b}`;
      let idx = colorMap.get(key);
      if (idx === undefined) {
        // Nearest-color fallback instead of dumping into index 1
        let bestIdx = 1;
        let minDist = Infinity;
        for (let p = 0; p < sortedColors.length; p++) {
          const sc = sortedColors[p];
          const d = (r - sc.r) ** 2 + (g - sc.g) ** 2 + (b - sc.b) ** 2;
          if (d < minDist) {
            minDist = d;
            bestIdx = p + 1;
          }
        }
        idx = bestIdx;
      }
      indices[i] = idx;
    }

    const colorCount = palette.length / 3;
    let tableBits = 1;
    while (1 << tableBits < colorCount && tableBits < 8) tableBits++;
    const tableSize = 1 << tableBits;
    while (palette.length < tableSize * 3) palette.push(0, 0, 0);

    // Graphic Control Extension (transparency index 0, disposal = 2)
    bytes.push(0x21, 0xf9, 0x04, 0x09);
    pushU16(delayCs);
    bytes.push(0x00, 0x00);

    // Image Descriptor
    bytes.push(0x2c);
    pushU16(0);
    pushU16(0);
    pushU16(width);
    pushU16(height);
    bytes.push(0x80 | (tableBits - 1));
    for (const c of palette) bytes.push(c);

    // Uncompressed LZW stream (minCodeSize = 8)
    const minCodeSize = 8;
    bytes.push(minCodeSize);
    const clearCode = 1 << minCodeSize;
    const eoiCode = clearCode + 1;
    const chunkSize = 120;
    for (let i = 0; i < indices.length; i += chunkSize) {
      const slice = indices.subarray(i, i + chunkSize);
      // Simple 9-bit code packing: ClearCode + pixels (+ EOI on last)
      const codes: number[] = [clearCode];
      for (let j = 0; j < slice.length; j++) codes.push(slice[j]);
      if (i + chunkSize >= indices.length) codes.push(eoiCode);

      const packed: number[] = [];
      let bitBuf = 0;
      let bitCount = 0;
      for (const code of codes) {
        bitBuf |= code << bitCount;
        bitCount += 9;
        while (bitCount >= 8) {
          packed.push(bitBuf & 0xff);
          bitBuf >>>= 8;
          bitCount -= 8;
        }
      }
      if (bitCount > 0) packed.push(bitBuf & 0xff);

      bytes.push(packed.length);
      for (const p of packed) bytes.push(p);
    }
    bytes.push(0x00); // Block terminator
  }

  bytes.push(0x3b); // GIF Trailer
  return new Uint8Array(bytes);
}
