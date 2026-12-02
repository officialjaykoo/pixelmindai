/**
 * Core types for PixelMind AI deterministic pixel engine.
 */

export type HexColor = string; // #RRGGBB or #RRGGBBAA

export interface RGBA {
  r: number;
  g: number;
  b: number;
  a: number;
}

export interface Point {
  x: number;
  y: number;
}

export interface Rect {
  x: number;
  y: number;
  width: number;
  height: number;
}

export const DEFAULT_LAYERS = [
  'Background',
  'Base Silhouette',
  'Main Body',
  'Details',
  'Shadow',
  'Highlight',
  'Outline',
] as const;

export interface Layer {
  id: string;
  name: string;
  visible: boolean;
  opacity: number; // 0.0 to 1.0
  /** Sparse map of "x,y" -> HexColor (#RRGGBBAA) */
  pixels: Record<string, HexColor>;
}

export interface PixelDocument {
  version: string;
  id: string;
  width: number;
  height: number;
  background: 'transparent' | HexColor;
  palette: HexColor[];
  layers: Layer[];
  activeLayerId: string;
}

export type CommandAction =
  | 'set_pixel'
  | 'erase_pixel'
  | 'draw_line'
  | 'draw_stroke'
  | 'draw_rect'
  | 'draw_circle'
  | 'draw_region'
  | 'flood_fill'
  | 'add_layer'
  | 'set_layer_visibility';

export interface PixelCommand {
  commandId: string;
  timestamp: string;
  layer: string; // layer id or layer name
  action: CommandAction;
  params: Record<string, unknown>;
}

export interface PixelDelta {
  layerId: string;
  x: number;
  y: number;
  prevColor: HexColor | null;
  nextColor: HexColor | null;
}

export interface HistoryEntry {
  command: PixelCommand;
  deltas: PixelDelta[];
}
